"""Pure observational comparisons for VitaSide's legacy what-if surface.

The public MCP tool is still named ``simulate_whatif`` for compatibility, but
this module deliberately computes historical associations rather than forecasts.
It has no MCP, API, filesystem, or cloud dependencies.
"""
from __future__ import annotations

from collections import defaultdict
import datetime as dt
import re
from typing import Any, Dict, Iterable, List, Mapping, Sequence

from analytics_depth import apply_fdr, binary_rate_comparison


SLEEP_POOR_RE = re.compile(
    r"(плох[аои]?\s+спал|бессонн|не\s+высп|insomnia|ночн\S*\s+пробужд|ворочал|рван\S*\s+сон)",
    re.I,
)
SLEEP_GOOD_RE = re.compile(
    r"(спал\s+отлично|хорош\S*\s+сон|выспал|крепк\S*\s+сон|good.?sleep)",
    re.I,
)


def evidence_completeness(sample_size: int) -> float:
    """Bounded sample-completeness indicator; never a probability of benefit."""
    if sample_size <= 0:
        return 0.0
    return round(min(0.8, sample_size / (sample_size + 12)), 2)


def classify_sleep(entry: Mapping[str, Any]) -> str:
    explicit = entry.get("sleep_quality")
    if explicit in {"good", "poor", "unknown"}:
        return str(explicit)
    text = str(entry.get("snippet", ""))
    if SLEEP_POOR_RE.search(text):
        return "poor"
    if SLEEP_GOOD_RE.search(text):
        return "good"
    return "unknown"


def _dated_entries(entries: Iterable[Mapping[str, Any]]) -> Dict[dt.date, Mapping[str, Any]]:
    result: Dict[dt.date, Mapping[str, Any]] = {}
    for entry in entries:
        try:
            day = dt.date.fromisoformat(str(entry.get("date", "")))
        except ValueError:
            continue
        result[day] = entry
    return result


def _sleep_groups(
    by_day: Mapping[dt.date, Mapping[str, Any]],
    targets: Sequence[str],
) -> Dict[str, Any]:
    counts = {
        "good": defaultdict(int),
        "poor": defaultdict(int),
        "combined": defaultdict(int),
    }
    totals = {"good": 0, "poor": 0, "combined": 0}
    pairs: List[Dict[str, Any]] = []

    for day, entry in sorted(by_day.items()):
        next_entry = by_day.get(day + dt.timedelta(days=1))
        quality = classify_sleep(entry)
        if next_entry is None or quality not in {"good", "poor"}:
            continue

        next_signals = set(next_entry.get("signals") or [])
        totals[quality] += 1
        totals["combined"] += 1
        for signal in targets:
            if signal in next_signals:
                counts[quality][signal] += 1
                counts["combined"][signal] += 1
        pairs.append({
            "sleep_day": day,
            "outcome_day": day + dt.timedelta(days=1),
            "quality": quality,
            "outcome_entry": next_entry,
        })

    return {"counts": counts, "totals": totals, "pairs": pairs}


def _evidence_grade(q_value: float | None, good_n: int, poor_n: int) -> str:
    if q_value is not None and q_value <= 0.10 and min(good_n, poor_n) >= 10:
        return "moderate"
    return "exploratory"


def _comparison_rows(targets: Sequence[str], groups: Mapping[str, Any]) -> List[Dict[str, Any]]:
    counts = groups["counts"]
    totals = groups["totals"]
    good_n, poor_n = totals["good"], totals["poor"]
    if min(good_n, poor_n) < 5:
        return []

    rows: List[Dict[str, Any]] = []
    for signal in targets:
        comparison = binary_rate_comparison(
            counts["good"][signal],
            good_n,
            counts["poor"][signal],
            poor_n,
        )
        rows.append({
            "signal": signal,
            "combined_day_after_rate": round(
                counts["combined"][signal] / totals["combined"], 3
            ),
            **comparison,
        })

    return apply_fdr(rows)


def _public_contrast(row: Mapping[str, Any], good_n: int, poor_n: int) -> Dict[str, Any]:
    poor_adjusted = float(row["group_b_rate_smoothed"])
    good_adjusted = float(row["group_a_rate_smoothed"])
    relative_change = (
        round((good_adjusted - poor_adjusted) / poor_adjusted * 100, 1)
        if poor_adjusted
        else None
    )
    difference = float(row["rate_difference"])
    ci_data = row["rate_difference_ci_95"]
    ci = [float(ci_data["low"]), float(ci_data["high"])]
    direction = "lower_after_good_sleep" if difference < 0 else "higher_or_equal_after_good_sleep"
    q_value = row.get("q_value")

    return {
        "signal": row["signal"],
        "combined_day_after_rate": row["combined_day_after_rate"],
        "observed_after_good_sleep_rate": row["group_a_rate"],
        "observed_after_poor_sleep_rate": row["group_b_rate"],
        "observed_after_good_sleep_rate_adjusted": good_adjusted,
        "observed_after_poor_sleep_rate_adjusted": poor_adjusted,
        "rate_difference_percentage_points": round(difference * 100, 1),
        "rate_difference_ci_95": ci,
        "rate_difference_ci_95_percentage_points": [round(value * 100, 1) for value in ci],
        "relative_change_percent": relative_change,
        "direction": direction,
        "p_value": row.get("p_value"),
        "q_value": q_value,
        "fdr_notable": bool(row.get("fdr_notable")),
        "evidence_grade": _evidence_grade(q_value, good_n, poor_n),
        "estimate_type": "historical_association_not_prediction",
        "causal_interpretation": False,
        # Compatibility aliases retained for clients of the original MVP schema.
        "current_day_after_rate": row["combined_day_after_rate"],
        "projected_day_after_rate": good_adjusted,
        "change_percent": relative_change,
        "absolute_change_percentage_points": round(difference * 100, 1),
        "legacy_projection_alias": (
            "projected_day_after_rate equals the adjusted observed good-sleep rate; "
            "it is not a forecast."
        ),
    }


def _citations(groups: Mapping[str, Any], targets: Sequence[str]) -> List[Dict[str, Any]]:
    citations: List[Dict[str, Any]] = []
    for pair in groups["pairs"]:
        if pair["quality"] != "poor":
            continue
        outcome = pair["outcome_entry"]
        if not set(outcome.get("signals") or []).intersection(targets):
            continue
        citations.append({
            "cause_date": pair["sleep_day"].isoformat(),
            "effect_date": pair["outcome_day"].isoformat(),
            "excerpt": str(outcome.get("snippet", ""))[:200],
        })
        if len(citations) == 3:
            break
    return citations


def compute_historical_sleep_contrasts(
    entries: Iterable[Mapping[str, Any]],
    scenario: Mapping[str, Any] | None = None,
) -> Dict[str, Any]:
    """Compare next-day target rates after good vs poor sleep in local history."""
    scenario = scenario or {}
    duration = int(scenario.get("duration_days", 14))
    targets = list(
        scenario.get("target_signals")
        or ["mood_low", "stress", "symptom_pain"]
    )
    intervention = str(scenario.get("intervention", "consistent_sleep_7_5h"))
    by_day = _dated_entries(entries)
    groups = _sleep_groups(by_day, targets)
    totals = groups["totals"]
    good_n, poor_n = totals["good"], totals["poor"]
    rows = _comparison_rows(targets, groups)
    contrasts = [_public_contrast(row, good_n, poor_n) for row in rows]
    similar = min(good_n, poor_n)

    result: Dict[str, Any] = {
        "schema_version": "2.0",
        "intervention": intervention,
        "duration_days": duration,
        "historical_contrasts": contrasts,
        "projected_outcomes": contrasts,
        "compatibility_note": (
            "projected_outcomes is a legacy alias for historical_contrasts and "
            "must not be interpreted as a forecast."
        ),
        "based_on": {
            "similar_periods": similar,
            "good_sleep_nights": good_n,
            "poor_sleep_nights": poor_n,
            "eligible_next_day_pairs": totals["combined"],
            "days_analyzed": len(by_day),
            "method": (
                "Observational comparison of next-calendar-day signal rates "
                "following good vs poor sleep nights in your history"
            ),
        },
        "confidence": evidence_completeness(similar),
        "confidence_interpretation": (
            "Evidence-completeness score based on the smaller comparison group; "
            "not a probability of benefit."
        ),
        "estimate_type": "historical_association_not_prediction",
        "causal_interpretation": False,
        "sources": _citations(groups, targets),
    }
    if not contrasts:
        result["note"] = (
            "At least five good-sleep and five poor-sleep nights with an actual "
            "next-calendar-day entry are required."
        )
    return result
