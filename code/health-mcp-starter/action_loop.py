"""Private, evidence-gated action loop for personal observations.

The action loop turns one dated personal pattern into a small, reversible
seven-day observation. It deliberately does not infer treatment effects,
diagnoses, or causality. State stays in the same private local-data boundary as
the rest of the dashboard's user-entered context.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import uuid
from typing import Any, Dict

from user_context import DATA_DIR, _atomic_write_text


ACTION_LOOP_PATH = DATA_DIR / "action_loop.json"
MAX_ACTION_LOOP_BYTES = 256 * 1024
OBSERVATION_DAYS = 7
DISCLAIMER = (
    "This is a personal observational exercise, not a diagnosis, prediction, "
    "or treatment recommendation. Do not change medication or clinical care here."
)

_UNSAFE_ACTION_PHRASES = (
    "change medication",
    "stop medication",
    "stop taking",
    "increase dose",
    "decrease dose",
    "diagnos",
    "prescrib",
    "treat ",
    "cure ",
    "изменить доз",
    "прекратить прием",
    "прекратить приём",
    "увеличить доз",
    "уменьшить доз",
    "диагноз",
    "лечить ",
    "вылечить ",
    "назначить ",
)


def is_safe_observation_action(action: str) -> bool:
    """Return whether an action stays outside diagnosis and treatment changes."""
    normalized = _clean_text(action, 500).lower()
    return bool(normalized) and not any(phrase in normalized for phrase in _UNSAFE_ACTION_PHRASES)


def _today(value: dt.date | None = None) -> dt.date:
    return value or dt.date.today()


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _empty_state() -> Dict[str, Any]:
    return {"version": 1, "active": None, "history": [], "updated_at": None}


def _clean_text(value: Any, limit: int) -> str:
    return " ".join(str(value or "").split())[:limit]


def _candidate_id(headline: str, action: str, evidence_date: str, quote: str) -> str:
    material = "\n".join((headline, action, evidence_date, quote)).encode("utf-8")
    return hashlib.sha256(material).hexdigest()[:16]


def build_recommendation(briefing: Dict[str, Any]) -> Dict[str, Any]:
    """Select the first reversible action backed by a dated local excerpt."""
    fallback_reason = "A dated, readable personal excerpt is required before suggesting an observation."
    first_blocked: Dict[str, Any] | None = None
    for insight in briefing.get("top_insights") or []:
        action = _clean_text(insight.get("action"), 500)
        if not action:
            continue
        headline = _clean_text(insight.get("headline"), 300)
        detail = _clean_text(insight.get("detail"), 800)
        evidence_date = _clean_text(insight.get("evidence_date"), 32)
        evidence_quote = _clean_text(insight.get("evidence_quote"), 500)
        low_quality = bool(insight.get("low_quality_evidence"))
        unsafe = not is_safe_observation_action(action)
        has_grounding = bool(evidence_date and evidence_quote)
        eligible = has_grounding and not low_quality and not unsafe

        if low_quality:
            reason = "The cited excerpt has low parser confidence; review it before acting."
        elif unsafe:
            reason = "Clinical or medication changes cannot be started as a VitaSide observation."
        elif not has_grounding:
            reason = fallback_reason
        else:
            reason = "Grounded in a dated personal excerpt; still observational and non-causal."

        candidate = {
            "id": _candidate_id(headline, action, evidence_date, evidence_quote),
            "eligible": eligible,
            "headline": headline or "Personal pattern to observe",
            "action": action,
            "detail": detail,
            "duration_days": OBSERVATION_DAYS,
            "evidence": {
                "date": evidence_date,
                "quote": evidence_quote,
                "parser_confidence": insight.get("evidence_parser_confidence"),
                "grade": (
                    "supported personal signal"
                    if insight.get("high_confidence_insight")
                    else "exploratory personal signal"
                ),
                "causal_interpretation": False,
            },
            "reason": reason,
            "disclaimer": DISCLAIMER,
        }
        if eligible:
            return candidate
        if first_blocked is None:
            first_blocked = candidate

    if first_blocked is not None:
        return first_blocked

    return {
        "id": "",
        "eligible": False,
        "headline": "Keep collecting short daily notes",
        "action": "Add one concise note about context, action, and what followed.",
        "detail": "VitaSide will wait for a dated personal pattern before proposing an observation.",
        "duration_days": OBSERVATION_DAYS,
        "evidence": {
            "date": "",
            "quote": "",
            "parser_confidence": None,
            "grade": "insufficient evidence",
            "causal_interpretation": False,
        },
        "reason": fallback_reason,
        "disclaimer": DISCLAIMER,
    }


def _load_state() -> Dict[str, Any]:
    if not ACTION_LOOP_PATH.exists():
        return _empty_state()
    if ACTION_LOOP_PATH.stat().st_size > MAX_ACTION_LOOP_BYTES:
        raise ValueError("Action-loop state exceeds the local size limit")
    try:
        payload = json.loads(ACTION_LOOP_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        backup = ACTION_LOOP_PATH.with_name(
            f"{ACTION_LOOP_PATH.stem}.broken-{uuid.uuid4().hex[:8]}.json"
        )
        ACTION_LOOP_PATH.replace(backup)
        state = _empty_state()
        state["storage_recovery"] = "invalid_json_quarantined"
        return state
    if not isinstance(payload, dict):
        raise ValueError("Action-loop state must be a JSON object")
    state = _empty_state()
    state.update(payload)
    state["history"] = list(state.get("history") or [])[:24]
    return state


def _save_state(state: Dict[str, Any]) -> None:
    state["updated_at"] = _now()
    serialized = json.dumps(state, ensure_ascii=False, indent=2)
    if len(serialized.encode("utf-8")) > MAX_ACTION_LOOP_BYTES:
        raise ValueError("Action-loop state exceeds the local size limit")
    _atomic_write_text(ACTION_LOOP_PATH, serialized)


def _present_active(active: Dict[str, Any] | None, today: dt.date) -> Dict[str, Any] | None:
    if not active:
        return None
    started = dt.date.fromisoformat(active["started_on"])
    review_on = dt.date.fromisoformat(active["review_on"])
    checkins = list(active.get("checkins") or [])
    today_checkin = next((row for row in checkins if row.get("date") == today.isoformat()), None)
    elapsed = max(0, (today - started).days)
    result = dict(active)
    result.update({
        "status": "review_due" if today >= review_on else "active",
        "day_number": min(OBSERVATION_DAYS, elapsed + 1),
        "completed_days": sum(1 for row in checkins if row.get("status") == "done"),
        "recorded_days": len(checkins),
        "today_checkin": today_checkin,
        "prompt": (
            "Today's check-in is recorded. You can change it if needed."
            if today_checkin
            else "Did you try this small action today?"
        ),
    })
    return result


def get_action_loop(briefing: Dict[str, Any], *, today: dt.date | None = None) -> Dict[str, Any]:
    current_day = _today(today)
    state = _load_state()
    active = _present_active(state.get("active"), current_day)
    recommendation = build_recommendation(briefing)
    if active and active.get("source_id") == recommendation.get("id"):
        recommendation = None
    return {
        "active": active,
        "recommendation": recommendation,
        "history_count": len(state.get("history") or []),
        "cadence": {"check_in": "daily", "review_after_days": OBSERVATION_DAYS},
        "privacy": {"storage": "local_only", "cloud_sync": False, "path_exposed": False},
        "disclaimer": DISCLAIMER,
    }


def get_action_loop_progress(*, today: dt.date | None = None) -> Dict[str, Any]:
    """Return current local progress without rebuilding evidence recommendations."""
    current_day = _today(today)
    state = _load_state()
    return {
        "active": _present_active(state.get("active"), current_day),
        "history_count": len(state.get("history") or []),
    }


def start_recommendation(
    briefing: Dict[str, Any], *, today: dt.date | None = None
) -> Dict[str, Any]:
    current_day = _today(today)
    state = _load_state()
    if state.get("active"):
        return get_action_loop(briefing, today=current_day)
    recommendation = build_recommendation(briefing)
    if not recommendation.get("eligible"):
        raise ValueError(recommendation.get("reason") or "Recommendation is not ready")
    review_on = current_day + dt.timedelta(days=OBSERVATION_DAYS)
    state["active"] = {
        "id": uuid.uuid4().hex[:12],
        "source_id": recommendation["id"],
        "headline": recommendation["headline"],
        "action": recommendation["action"],
        "detail": recommendation["detail"],
        "evidence": recommendation["evidence"],
        "started_on": current_day.isoformat(),
        "review_on": review_on.isoformat(),
        "checkins": [],
    }
    _save_state(state)
    return get_action_loop(briefing, today=current_day)


def record_check_in(
    briefing: Dict[str, Any],
    status: str,
    note: str = "",
    *,
    today: dt.date | None = None,
) -> Dict[str, Any]:
    if status not in {"done", "not_today"}:
        raise ValueError("Check-in status must be 'done' or 'not_today'")
    clean_note = _clean_text(note, 280)
    if len(str(note or "").strip()) > 280:
        raise ValueError("Check-in note must be 280 characters or fewer")
    current_day = _today(today)
    state = _load_state()
    active = state.get("active")
    if not active:
        raise ValueError("No active observation")
    row = {"date": current_day.isoformat(), "status": status}
    if clean_note:
        row["note"] = clean_note
    checkins = [item for item in active.get("checkins") or [] if item.get("date") != row["date"]]
    checkins.append(row)
    checkins.sort(key=lambda item: item.get("date", ""))
    active["checkins"] = checkins[-OBSERVATION_DAYS:]
    _save_state(state)
    return get_action_loop(briefing, today=current_day)


def get_observation_history() -> list[Dict[str, Any]]:
    """Return an isolated local copy for privacy-safe pilot summarization."""
    return json.loads(json.dumps(_load_state().get("history") or []))


def close_observation(
    briefing: Dict[str, Any],
    decision: str = "reviewed",
    reflection: str = "",
    helpfulness_rating: int | None = None,
    *,
    today: dt.date | None = None,
) -> Dict[str, Any]:
    if decision not in {"reviewed", "continue_later", "stop"}:
        raise ValueError("Unsupported observation decision")
    if len(str(reflection or "").strip()) > 1000:
        raise ValueError("Reflection must be 1000 characters or fewer")
    if (
        helpfulness_rating is not None
        and (isinstance(helpfulness_rating, bool) or helpfulness_rating not in {1, 2, 3, 4, 5})
    ):
        raise ValueError("Helpfulness rating must be between 1 and 5")
    current_day = _today(today)
    state = _load_state()
    active = state.get("active")
    if not active:
        raise ValueError("No active observation")
    completed = dict(active)
    completed.update({
        "closed_on": current_day.isoformat(),
        "decision": decision,
        "reflection": _clean_text(reflection, 1000),
    })
    if helpfulness_rating is not None:
        completed["helpfulness_rating"] = helpfulness_rating
    state["history"] = [completed, *(state.get("history") or [])][:24]
    state["active"] = None
    _save_state(state)
    return get_action_loop(briefing, today=current_day)
