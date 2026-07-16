"""Production gates for statistical semantics and uncertainty reporting."""
from __future__ import annotations

import datetime

import pytest

from analytics_depth import (
    add_pvalues,
    apply_fdr,
    binary_rate_comparison,
    compute_temporal_associations,
    wilson_interval,
)
from historical_contrasts import compute_historical_sleep_contrasts
from n1_compare import run_n1_compare


def test_wilson_interval_handles_zero_without_false_certainty():
    low, high = wilson_interval(0, 8)
    assert low == 0.0
    assert high is not None and high > 0.2


def test_binary_rate_comparison_uses_real_counts_and_nonzero_smoothing():
    result = binary_rate_comparison(0, 8, 3, 10)
    assert result["group_a_rate"] == 0.0
    assert result["group_a_rate_smoothed"] > 0.0
    assert result["rate_difference_ci_95"]["high"] > 0.0
    assert result["causal_interpretation"] is False


def test_apply_fdr_marks_only_adjusted_results():
    rows = apply_fdr([
        {"p_value": 0.001},
        {"p_value": 0.02},
        {"p_value": 0.2},
    ])
    assert rows[0]["q_value"] == pytest.approx(0.003)
    assert rows[0]["fdr_notable"] is True
    assert rows[2]["fdr_notable"] is False


def test_temporal_associations_report_observed_support_and_fdr():
    start = datetime.date(2026, 1, 1)
    dates = [(start + datetime.timedelta(days=i)).isoformat() for i in range(40)]
    by_date = {d: set() for d in dates}
    for i in range(10):
        by_date[dates[i]].add("exposure")
        if i < 8:
            by_date[dates[i + 1]].add("outcome")
    by_date[dates[25]].add("outcome")
    by_date[dates[31]].add("outcome")

    rows = compute_temporal_associations(
        by_date,
        dates,
        ["exposure", "outcome"],
        max_lag=1,
    )
    result = next(row for row in rows if row["cause"] == "exposure")
    assert result["exposure_count"] == 10
    assert result["exposed_outcomes"] == 8
    assert result["control_count"] == 29
    assert result["p_value"] is not None
    assert result["q_value"] is not None
    assert result["causal_interpretation"] is False


def test_add_pvalues_refuses_to_invent_missing_sample_counts():
    rows = add_pvalues([{"probability": 0.8, "lift_ratio": 3.0}], n_days=90)
    assert rows[0]["p_value"] is None
    assert rows[0]["statistically_note"] == "not_tested_missing_counts"


def test_n1_compare_is_explicitly_observational():
    start = datetime.date(2026, 2, 1)
    entries = []
    for i in range(30):
        signals = []
        if i % 3 == 0:
            signals.append("stress")
        if i % 3 == 1:
            signals.append("mood_low")
        entries.append({
            "date": (start + datetime.timedelta(days=i)).isoformat(),
            "signals": signals,
            "snippet": "tracked day",
        })

    result = run_n1_compare(entries, "stress", "mood_low", window_days=1)
    assert result["causal_interpretation"] is False
    assert result["estimate_type"] == "observational_within_person_association"
    assert result["confidence"] in {"low", "exploratory"}
    assert result["limitations"]


def test_historical_contrasts_include_both_directions_without_cherry_picking():
    start = datetime.date(2026, 3, 1)
    entries = []
    for index in range(12):
        sleep_day = start + datetime.timedelta(days=index * 2)
        quality = "good" if index < 6 else "poor"
        outcome_signals = []
        if (quality == "good" and index < 5) or (quality == "poor" and index == 6):
            outcome_signals.append("stress")
        if (quality == "good" and index == 0) or (quality == "poor" and index < 11):
            outcome_signals.append("mood_low")
        entries.extend([
            {
                "date": sleep_day.isoformat(),
                "signals": ["sleep"],
                "sleep_quality": quality,
                "snippet": f"{quality} sleep",
            },
            {
                "date": (sleep_day + datetime.timedelta(days=1)).isoformat(),
                "signals": outcome_signals,
                "snippet": "tracked outcome",
            },
        ])

    result = compute_historical_sleep_contrasts(
        entries,
        {"target_signals": ["stress", "mood_low"]},
    )
    by_signal = {row["signal"]: row for row in result["historical_contrasts"]}
    assert set(by_signal) == {"stress", "mood_low"}
    assert by_signal["stress"]["rate_difference_percentage_points"] > 0
    assert by_signal["mood_low"]["rate_difference_percentage_points"] < 0
    assert len(by_signal["stress"]["rate_difference_ci_95_percentage_points"]) == 2
    assert result["projected_outcomes"] is result["historical_contrasts"]
    assert result["causal_interpretation"] is False


def test_historical_contrasts_do_not_treat_calendar_gaps_as_next_day():
    entries = [
        {
            "date": "2026-04-01",
            "signals": ["sleep"],
            "sleep_quality": "good",
            "snippet": "good sleep",
        },
        {"date": "2026-04-03", "signals": ["stress"], "snippet": "stress"},
    ]
    result = compute_historical_sleep_contrasts(entries, {"target_signals": ["stress"]})
    assert result["based_on"]["eligible_next_day_pairs"] == 0
    assert result["historical_contrasts"] == []
