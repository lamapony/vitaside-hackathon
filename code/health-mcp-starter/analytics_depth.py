"""Deeper analytics: p-values, weekly rollups, period comparison."""
from __future__ import annotations

import datetime
import math
from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    from scipy import stats as sp_stats
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False


def wilson_interval(successes: int, total: int, z: float = 1.96) -> Tuple[Optional[float], Optional[float]]:
    """95% Wilson score interval for a binomial rate."""
    if total <= 0 or successes < 0 or successes > total:
        return None, None
    rate = successes / total
    z2 = z * z
    denominator = 1 + z2 / total
    centre = (rate + z2 / (2 * total)) / denominator
    margin = z * math.sqrt((rate * (1 - rate) + z2 / (4 * total)) / total) / denominator
    return round(max(0.0, centre - margin), 3), round(min(1.0, centre + margin), 3)


def binary_rate_comparison(
    group_a_successes: int,
    group_a_total: int,
    group_b_successes: int,
    group_b_total: int,
) -> Dict[str, Any]:
    """Compare two observed rates without claiming a causal effect."""
    if min(group_a_total, group_b_total) <= 0:
        raise ValueError("Both comparison groups must contain observations")
    if not (0 <= group_a_successes <= group_a_total and 0 <= group_b_successes <= group_b_total):
        raise ValueError("Success counts must be within their group totals")

    rate_a = group_a_successes / group_a_total
    rate_b = group_b_successes / group_b_total
    smoothed_a = (group_a_successes + 0.5) / (group_a_total + 1)
    smoothed_b = (group_b_successes + 0.5) / (group_b_total + 1)
    ci_a = wilson_interval(group_a_successes, group_a_total)
    ci_b = wilson_interval(group_b_successes, group_b_total)
    diff_low = None if ci_a[0] is None or ci_b[1] is None else round(ci_a[0] - ci_b[1], 3)
    diff_high = None if ci_a[1] is None or ci_b[0] is None else round(ci_a[1] - ci_b[0], 3)

    p_value: Optional[float] = None
    if HAS_SCIPY:
        table = [
            [group_a_successes, group_a_total - group_a_successes],
            [group_b_successes, group_b_total - group_b_successes],
        ]
        try:
            _, p_value = sp_stats.fisher_exact(table)
            p_value = round(float(p_value), 6)
        except (TypeError, ValueError):
            p_value = None

    return {
        "group_a_rate": round(rate_a, 3),
        "group_b_rate": round(rate_b, 3),
        "group_a_rate_smoothed": round(smoothed_a, 3),
        "group_b_rate_smoothed": round(smoothed_b, 3),
        "rate_difference": round(rate_a - rate_b, 3),
        "rate_difference_ci_95": {"low": diff_low, "high": diff_high},
        "group_a_ci_95": {"low": ci_a[0], "high": ci_a[1]},
        "group_b_ci_95": {"low": ci_b[0], "high": ci_b[1]},
        "lift_ratio_adjusted": round(smoothed_a / smoothed_b, 3),
        "p_value": p_value,
        "causal_interpretation": False,
    }


def apply_fdr(correlations: List[Dict], threshold: float = 0.10) -> List[Dict]:
    """Benjamini–Hochberg q-values on exploratory p-values."""
    indexed = [(i, c) for i, c in enumerate(correlations) if c.get("p_value") is not None]
    if not indexed:
        return correlations
    m = len(indexed)
    sorted_rows = sorted(indexed, key=lambda x: x[1]["p_value"])
    q_assign: Dict[int, float] = {}
    prev_q = 1.0
    for rank, (idx, row) in enumerate(reversed(sorted_rows), start=1):
        p = row["p_value"]
        q = min(prev_q, p * m / (m - rank + 1))
        q_assign[idx] = round(q, 4)
        prev_q = q
    out = []
    for i, c in enumerate(correlations):
        row = dict(c)
        if i in q_assign:
            row["q_value"] = q_assign[i]
            row["fdr_threshold"] = threshold
            row["fdr_notable"] = q_assign[i] <= threshold
        out.append(row)
    return out


def add_pvalues(correlations: List[Dict], n_days: int) -> List[Dict]:
    """Compatibility helper using real counts only; never invent sample sizes."""
    if not HAS_SCIPY or n_days < 14:
        return correlations
    out = []
    for c in correlations:
        row = dict(c)
        if row.get("p_value") is not None:
            out.append(row)
            continue
        exp_total = row.get("exposure_count")
        exp_success = row.get("exposed_outcomes")
        ctrl_total = row.get("control_count")
        ctrl_success = row.get("control_outcomes")
        if None in (exp_total, exp_success, ctrl_total, ctrl_success):
            row["p_value"] = None
            row["statistically_note"] = "not_tested_missing_counts"
            out.append(row)
            continue
        try:
            comparison = binary_rate_comparison(exp_success, exp_total, ctrl_success, ctrl_total)
            row.update(comparison)
            pval = comparison.get("p_value")
            row["statistically_note"] = "exploratory" if pval is None or pval > 0.05 else "preliminary"
        except (TypeError, ValueError):
            row["p_value"] = None
        out.append(row)
    return out


def compute_temporal_associations(
    by_date: Dict[str, Iterable[str]],
    date_list: List[str],
    signals: Iterable[str],
    *,
    max_lag: int = 3,
    min_exposure: int = 5,
    min_control: int = 5,
    min_joint: int = 2,
) -> List[Dict[str, Any]]:
    """Observed lagged associations with real support, Fisher tests, and FDR."""
    tested: List[Dict[str, Any]] = []
    signal_list = list(signals)
    for cause in signal_list:
        for effect in signal_list:
            if cause == effect:
                continue
            for lag in range(1, max_lag + 1):
                valid = [(date_list[i], date_list[i + lag]) for i in range(len(date_list) - lag)]
                exposure_pairs = [(d, future) for d, future in valid if cause in set(by_date.get(d, []))]
                control_pairs = [(d, future) for d, future in valid if cause not in set(by_date.get(d, []))]
                if len(exposure_pairs) < min_exposure or len(control_pairs) < min_control:
                    continue
                exposed_outcomes = sum(1 for _, future in exposure_pairs if effect in set(by_date.get(future, [])))
                control_outcomes = sum(1 for _, future in control_pairs if effect in set(by_date.get(future, [])))
                comparison = binary_rate_comparison(
                    exposed_outcomes,
                    len(exposure_pairs),
                    control_outcomes,
                    len(control_pairs),
                )
                tested.append(
                    {
                        "cause": cause,
                        "effect": effect,
                        "lag": lag,
                        "probability": comparison["group_a_rate"],
                        "base_probability": comparison["group_b_rate"],
                        "lift_ratio": comparison["lift_ratio_adjusted"],
                        "exposure_count": len(exposure_pairs),
                        "control_count": len(control_pairs),
                        "exposed_outcomes": exposed_outcomes,
                        "control_outcomes": control_outcomes,
                        "example_dates": [
                            d for d, future in exposure_pairs if effect in set(by_date.get(future, []))
                        ][:3],
                        "support": {
                            "exposure_days": len(exposure_pairs),
                            "control_days": len(control_pairs),
                            "joint_events": exposed_outcomes,
                        },
                        **comparison,
                    }
                )

    tested = apply_fdr(tested)
    positive: List[Dict[str, Any]] = []
    for row in tested:
        if row["exposed_outcomes"] < min_joint or row["lift_ratio"] <= 1.2:
            continue
        q_value = row.get("q_value")
        if q_value is not None and q_value <= 0.10 and row["exposure_count"] >= 10:
            grade = "moderate"
        elif row.get("p_value") is not None and row["p_value"] <= 0.05:
            grade = "preliminary"
        else:
            grade = "exploratory"
        row["evidence_grade"] = grade
        row["statistically_note"] = (
            "fdr_notable" if row.get("fdr_notable") else "exploratory_not_fdr_confirmed"
        )
        positive.append(row)

    positive.sort(
        key=lambda row: (
            not bool(row.get("fdr_notable")),
            row.get("q_value", 1.0),
            -row.get("exposed_outcomes", 0),
            -row.get("lift_ratio", 0),
        )
    )
    return positive[:15]


def weekly_summary(entries: List[Dict]) -> Dict[str, Any]:
    by_week: Dict[str, Counter] = defaultdict(Counter)
    for e in entries:
        d = e.get("date")
        if not d:
            continue
        try:
            dt = datetime.date.fromisoformat(d)
            week = dt.isocalendar()
            key = f"{week.year}-W{week.week:02d}"
        except ValueError:
            continue
        for s in e.get("signals", []):
            by_week[key][s] += 1

    weeks = sorted(by_week.keys())[-8:]
    return {
        "weeks": [
            {"week": w, "signals": dict(by_week[w]), "total_signal_hits": sum(by_week[w].values())}
            for w in weeks
        ],
        "week_count": len(weeks),
    }


def compare_periods(entries: List[Dict], recent_days: int = 14) -> Dict[str, Any]:
    by_date: Dict[str, List[str]] = {}
    for e in entries:
        d = e.get("date")
        if d:
            by_date[d] = e.get("signals", [])

    dates = sorted(by_date.keys())
    if len(dates) < recent_days * 2:
        return {"note": "Need more days for period comparison", "recent_days": 0}

    recent = set(dates[-recent_days:])
    prior = set(dates[-recent_days * 2 : -recent_days])

    def freq(days_set):
        c = Counter()
        for d in days_set:
            for s in by_date.get(d, []):
                c[s] += 1
        n = len(days_set) or 1
        return {k: round(v / n, 3) for k, v in c.items()}

    f_recent = freq(recent)
    f_prior = freq(prior)
    deltas = []
    all_sigs = set(f_recent) | set(f_prior)
    for s in all_sigs:
        delta = f_recent.get(s, 0) - f_prior.get(s, 0)
        if abs(delta) >= 0.05:
            deltas.append({"signal": s, "recent_freq": f_recent.get(s, 0),
                           "prior_freq": f_prior.get(s, 0), "delta": round(delta, 3)})

    deltas.sort(key=lambda x: abs(x["delta"]), reverse=True)
    return {
        "recent_days": recent_days,
        "recent_range": [min(recent), max(recent)],
        "prior_range": [min(prior), max(prior)],
        "deltas": deltas[:10],
    }
