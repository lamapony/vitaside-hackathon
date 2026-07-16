"""
Actionable insights — the product moat vs generic LLM chat.

Every insight MUST cite a date + excerpt or a computed stat from the user's vault.
No generic wellness advice.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from omi_parser_quality import HIGH_CONFIDENCE_INSIGHT_THRESHOLD, LOW_QUALITY_THRESHOLD

SIGNAL_LABELS = {
    "sleep": "sleep issues",
    "stress": "stress",
    "mood_low": "low mood",
    "mood_good": "good mood",
    "exercise": "exercise",
    "caffeine_alcohol": "late caffeine/alcohol",
    "symptom_pain": "pain/fatigue",
    "social": "social activity",
}


def _label(sig: str) -> str:
    return SIGNAL_LABELS.get(sig, sig.replace("_", " "))


def build_actionable_briefing(
    analysis: Dict[str, Any],
    merge: Dict[str, Any],
    whatif: Dict[str, Any],
    period_compare: Optional[Dict[str, Any]] = None,
    smart: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    days = analysis.get("unique_dates", 0)
    files = analysis.get("files_scanned", 0)
    insights: List[Dict[str, Any]] = []

    for c in analysis.get("temporal_correlations", [])[:3]:
        cause, effect = c.get("cause", "?"), c.get("effect", "?")
        lag = c.get("lag", 1)
        cite = (c.get("citations") or [{}])[0]
        ex_dates = c.get("example_dates", [])
        pc = cite.get("parser_confidence")
        low_q = bool(cite.get("low_quality_excerpt")) or (
            pc is not None and float(pc) < LOW_QUALITY_THRESHOLD
        )
        support = c.get("support") or {}
        detail = (
            f"Observed in {support.get('exposure_days', len(ex_dates))} exposure days vs "
            f"{support.get('control_days', 0)} control days: {_label(effect)} followed {_label(cause)} "
            f"at {c.get('probability', 0)*100:.0f}% vs {c.get('base_probability', 0)*100:.0f}% "
            f"(adjusted lift {c.get('lift_ratio')}×, evidence {c.get('evidence_grade', 'exploratory')}, "
            f"FDR q={c.get('q_value')})."
        )
        if low_q:
            detail += " ⚠ Low parser confidence on cited excerpt — treat as exploratory."
        insights.append({
            "rank": len(insights) + 1,
            "headline": f"{_label(cause).title()} → {_label(effect)} about {lag} day(s) later",
            "detail": detail,
            "evidence_date": cite.get("date", ex_dates[0] if ex_dates else ""),
            "evidence_quote": (cite.get("excerpt") or "")[:140],
            "evidence_parser_confidence": pc,
            "low_quality_evidence": low_q,
            "high_confidence_insight": not low_q and bool(c.get("fdr_notable")),
            "causal_interpretation": False,
            "action": f"Track whether reducing {_label(cause)} changes {_label(effect)} next week.",
            "why_not_llm": f"Grounded in {files} files / {days} days — LLM has no access to your Omi vault.",
        })

    for ins in merge.get("merged_insights", [])[:2]:
        insights.append({
            "rank": len(insights) + 1,
            "headline": ins.get("description", "Wearable + voice note alignment"),
            "detail": f"Matched on {ins.get('count', 0)} days where Omi notes and Apple data overlap ({merge.get('overlap_days', 0)} overlap days total).",
            "evidence_date": "",
            "evidence_quote": "",
            "action": "Bring this alignment chart to your doctor — subjective vs objective on same dates.",
            "why_not_llm": "Cross-source merge on dates — ChatGPT cannot read your local Apple export + Omi files together.",
        })

    contrasts = whatif.get("historical_contrasts") or whatif.get("projected_outcomes") or []
    for p in contrasts[:1]:
        based = whatif.get("based_on", {})
        absolute_points = abs(float(p.get("rate_difference_percentage_points") or 0))
        insights.append({
            "rank": len(insights) + 1,
            "headline": f"Historical sleep contrast: {_label(p.get('signal', ''))} differed by ~{absolute_points:.0f} percentage points",
            "detail": (
                f"Based on {based.get('good_sleep_nights', 0)} good vs {based.get('poor_sleep_nights', 0)} poor sleep nights "
                f"in your history (95% CI {p.get('rate_difference_ci_95_percentage_points')} percentage points). Evidence is "
                f"{p.get('evidence_grade', 'exploratory')}; this is an association, not a prediction."
            ),
            "evidence_date": (whatif.get("sources") or [{}])[0].get("cause_date", ""),
            "evidence_quote": (whatif.get("sources") or [{}])[0].get("excerpt", "")[:140],
            "action": "Use as a discussion starter — not a prescription.",
            "why_not_llm": "Observed contrast uses YOUR good/poor sleep periods — not population averages from training data.",
            "causal_interpretation": False,
        })

    if period_compare and period_compare.get("deltas"):
        d = period_compare["deltas"][0]
        insights.append({
            "rank": len(insights) + 1,
            "headline": f"Recent weeks: { _label(d['signal'])} {'up' if d['delta'] > 0 else 'down'} vs prior period",
            "detail": f"Frequency {d['recent_freq']} now vs {d['prior_freq']} before (Δ{d['delta']:+.2f}/day).",
            "evidence_date": period_compare.get("recent_range", ["", ""])[0],
            "evidence_quote": "",
            "action": "Check if a life event explains the shift.",
            "why_not_llm": "Computed window comparison on your timeline — not a vague 'how have you been feeling'.",
        })

    # Personal intelligence layer (baselines, weekday, attention)
    if smart:
        for att in smart.get("attention_now", [])[:2]:
            insights.append({
                "rank": len(insights) + 1,
                "headline": att.get("headline", "Personal attention signal"),
                "detail": att.get("detail", ""),
                "evidence_date": att.get("evidence_date", ""),
                "evidence_quote": (att.get("evidence_quote") or "")[:140],
                "action": att.get("action", "Track this week and note triggers."),
                "why_not_llm": "Compared to YOUR rolling baseline — not population 'normal' ranges.",
                "source": "smart_attention",
            })

        for w in smart.get("weekday_effects", [])[:1]:
            ex_date = (w.get("example_dates") or [""])[0]
            insights.append({
                "rank": len(insights) + 1,
                "headline": f"{_label(w['signal']).title()} spikes on {w['weekday_name']}s for you",
                "detail": (
                    f"On {w['weekday_name']}s: {w['weekday_freq']:.0%} vs your overall {w['overall_freq']:.0%} "
                    f"(lift {w['lift']}×, {w['occurrences']} occurrences)."
                ),
                "evidence_date": ex_date,
                "evidence_quote": "",
                "action": f"Plan recovery or lighter load on {w['weekday_name']} if pattern continues.",
                "why_not_llm": "Your weekday histogram from local vault — ChatGPT doesn't know your Mon vs Fri pattern.",
                "source": "weekday_effect",
            })

        ranked = smart.get("ranked_correlations") or []
        if ranked and ranked[0].get("composite_score", 0) > 0.5:
            top = ranked[0]
            cite = (top.get("citations") or [{}])[0]
            if not any(i.get("headline", "").startswith(_label(top.get("cause", "")).title()) for i in insights[:3]):
                insights.append({
                    "rank": len(insights) + 1,
                    "headline": (
                        f"Most supported personal link: {_label(top.get('cause', ''))} → {_label(top.get('effect', ''))}"
                        if top.get("fdr_notable")
                        else f"Exploratory pattern to track: {_label(top.get('cause', ''))} → {_label(top.get('effect', ''))}"
                    ),
                    "detail": (
                        f"Composite score {top.get('composite_score')} "
                        f"(consistency {top.get('consistency', 0):.0%}, adjusted lift {top.get('lift_ratio')}×, "
                        f"FDR q={top.get('q_value')})."
                    ),
                    "evidence_date": cite.get("date", ""),
                    "evidence_quote": (cite.get("excerpt") or "")[:140],
                    "action": "Bring this ranked chain to your doctor with dated notes.",
                    "why_not_llm": "Multi-factor ranking on your timeline — not single lift heuristic.",
                    "source": "smart_correlation_rank",
                })

    # Re-rank: lead with cited correlations (pitch moat), then attention/weekday
    priority = {
        "smart_correlation_rank": 1,
        "weekday_effect": 2,
        "smart_attention": 3,
    }
    insights.sort(key=lambda x: (priority.get(x.get("source"), 0), x.get("rank", 99)))
    for i, ins in enumerate(insights[:8], 1):
        ins["rank"] = i

    one_liner = insights[0]["headline"] if insights else "Collect more daily notes to surface personal patterns."

    return {
        "one_liner": one_liner,
        "top_insights": insights[:5],
        "data_footprint": {
            "days_analyzed": days,
            "files_scanned": files,
            "overlap_days": merge.get("overlap_days", 0),
            "data_mode": analysis.get("data_mode", "unknown"),
        },
        "vs_generic_llm": [
            "Reads YOUR local Omi + Apple files — zero cloud upload",
            "Every pattern links to dated excerpts from your notes",
            "Historical contrasts use YOUR good/bad sleep history — not internet averages",
            "Audit log proves exactly which files were read",
        ],
    }


def format_briefing_terminal(brief: Dict[str, Any]) -> str:
    lines = [
        "",
        "╔══════════════════════════════════════════════════════════╗",
        "║  VITASIDE — YOUR DATA, NOT GENERIC ADVICE                ║",
        "╚══════════════════════════════════════════════════════════╝",
        "",
        f"📌 {brief['one_liner']}",
        "",
    ]
    for ins in brief.get("top_insights", [])[:3]:
        lines.append(f"  {ins['rank']}. {ins['headline']}")
        lines.append(f"     {ins['detail']}")
        if ins.get("evidence_quote"):
            lines.append(f"     📎 {ins.get('evidence_date')}: \"{ins['evidence_quote'][:90]}…\"")
        lines.append(f"     → {ins['action']}")
        lines.append("")
    lines.append("  Why not just ask ChatGPT?")
    for v in brief.get("vs_generic_llm", []):
        lines.append(f"     • {v}")
    lines.append("")
    return "\n".join(lines)
