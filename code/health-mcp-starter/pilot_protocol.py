"""Private field-pilot protocol and de-identified completion proof.

The local state contains only a random participant identifier and consent
flags. Health excerpts, actions, notes, file paths, and identity fields are
never copied into the shareable proof.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import uuid
from pathlib import Path
from typing import Any, Dict, Iterable

from action_loop import OBSERVATION_DAYS, is_safe_observation_action
from user_context import DATA_DIR, _atomic_write_text


PILOT_PATH = DATA_DIR / "pilot.json"
DEMO_VAULT_PATH = Path(__file__).resolve().parent / "demo-data" / "vault"
MAX_PILOT_BYTES = 64 * 1024
PILOT_DAYS = 14
MIN_CHECKINS = 5
TARGET_PARTICIPANTS = 3
HELPFUL_RATING = 4
CONSENT_VERSION = "1.1"
CALENDAR_NAME = "Private 7-day observation"


def _today(value: dt.date | None = None) -> dt.date:
    return value or dt.date.today()


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _empty_state() -> Dict[str, Any]:
    return {"version": 1, "participant": None, "updated_at": None}


def _load_state() -> Dict[str, Any]:
    if not PILOT_PATH.exists():
        return _empty_state()
    if PILOT_PATH.stat().st_size > MAX_PILOT_BYTES:
        raise ValueError("Pilot state exceeds the local size limit")
    try:
        payload = json.loads(PILOT_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        backup = PILOT_PATH.with_name(f"{PILOT_PATH.stem}.broken-{uuid.uuid4().hex[:8]}.json")
        PILOT_PATH.replace(backup)
        state = _empty_state()
        state["storage_recovery"] = "invalid_json_quarantined"
        return state
    if not isinstance(payload, dict):
        raise ValueError("Pilot state must be a JSON object")
    state = _empty_state()
    state.update(payload)
    return state


def _save_state(state: Dict[str, Any]) -> None:
    state["updated_at"] = _now()
    serialized = json.dumps(state, ensure_ascii=False, indent=2)
    if len(serialized.encode("utf-8")) > MAX_PILOT_BYTES:
        raise ValueError("Pilot state exceeds the local size limit")
    _atomic_write_text(PILOT_PATH, serialized)


def enroll_participant(
    *,
    local_health_data: bool,
    real_personal_data: bool,
    summary_export: bool,
    non_diagnostic: bool,
    today: dt.date | None = None,
) -> Dict[str, Any]:
    """Record explicit local consent without collecting identity data."""
    if not all((local_health_data, real_personal_data, summary_export, non_diagnostic)):
        raise ValueError("All pilot consent and real-data attestations are required")
    current_day = _today(today)
    state = _load_state()
    current = state.get("participant")
    if current and not current.get("withdrawn_on"):
        return json.loads(json.dumps(current))
    participant = {
        "id": uuid.uuid4().hex[:16],
        "enrolled_on": current_day.isoformat(),
        "ends_on": (current_day + dt.timedelta(days=PILOT_DAYS)).isoformat(),
        "consent": {
            "version": CONSENT_VERSION,
            "recorded_on": current_day.isoformat(),
            "local_health_data": True,
            "real_personal_data": True,
            "summary_export": True,
            "non_diagnostic": True,
        },
    }
    state["participant"] = participant
    _save_state(state)
    return json.loads(json.dumps(participant))


def withdraw_participant(*, today: dt.date | None = None) -> Dict[str, Any]:
    """Withdraw locally; withdrawn participants cannot generate proof."""
    state = _load_state()
    participant = state.get("participant")
    if not participant:
        raise ValueError("No enrolled pilot participant")
    participant["withdrawn_on"] = _today(today).isoformat()
    _save_state(state)
    return json.loads(json.dumps(participant))


def has_active_pilot_consent() -> bool:
    """Return whether local health-source inspection is currently consented."""
    participant = _load_state().get("participant")
    if not participant or participant.get("withdrawn_on"):
        return False
    consent = participant.get("consent") or {}
    return all(
        consent.get(key) is True
        for key in (
            "local_health_data",
            "real_personal_data",
            "summary_export",
            "non_diagnostic",
        )
    )


def build_pilot_calendar(action_loop: Dict[str, Any]) -> str:
    """Create generic all-day reminders without copying any health content."""
    active = action_loop.get("active")
    if not active:
        raise ValueError("Start a private observation before downloading reminders")
    try:
        started = dt.date.fromisoformat(str(active["started_on"]))
        review_on = dt.date.fromisoformat(str(active["review_on"]))
    except (KeyError, ValueError) as exc:
        raise ValueError("Active observation dates are invalid") from exc
    if review_on < started + dt.timedelta(days=OBSERVATION_DAYS):
        raise ValueError("Observation review must be at least seven days after start")

    opaque_id = hashlib.sha256(str(active.get("id") or "local").encode("utf-8")).hexdigest()[:16]
    generated = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//VitaSide//Private Observation Reminders//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{CALENDAR_NAME}",
    ]

    def add_event(day: dt.date, summary: str, kind: str) -> None:
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{opaque_id}-{kind}-{day.strftime('%Y%m%d')}@local.vitaside",
            f"DTSTAMP:{generated}",
            f"DTSTART;VALUE=DATE:{day.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{(day + dt.timedelta(days=1)).strftime('%Y%m%d')}",
            f"SUMMARY:{summary}",
            "DESCRIPTION:Open VitaSide on this device. No health details are included.",
            "CLASS:PRIVATE",
            "TRANSP:TRANSPARENT",
            "END:VEVENT",
        ])

    for offset in range(OBSERVATION_DAYS):
        add_event(started + dt.timedelta(days=offset), "Private daily check-in", "checkin")
    add_event(review_on, "Private observation review", "review")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def _real_sources(snapshot: Dict[str, Any]) -> list[str]:
    """Return conservative real-local source identifiers, never paths."""
    mode = str(snapshot.get("data_mode") or "")
    real: list[str] = []
    for source in snapshot.get("sources") or []:
        source_id = str(source.get("id") or "")
        status = str(source.get("status") or "")
        stats = source.get("stats") or {}
        if source_id == "omi_vault":
            resolved_path = source.get("resolved_path")
            try:
                points_to_demo = bool(
                    resolved_path
                    and Path(str(resolved_path)).expanduser().resolve() == DEMO_VAULT_PATH.resolve()
                )
            except OSError:
                points_to_demo = True
            if (
                mode != "demo"
                and not points_to_demo
                and status == "connected"
                and int(stats.get("scoped_parseable") or 0) > 0
            ):
                real.append(source_id)
        elif source_id in {"apple_health", "google_health"}:
            if status == "connected" and stats.get("mode") == "real":
                real.append(source_id)
        elif source_id in {"doctor_device", "wearables_lane"}:
            if status in {"connected", "active"} and int(stats.get("event_count") or 0) > 0:
                real.append(source_id)
    return sorted(set(real))


def _observation_summary(
    observation: Dict[str, Any] | None,
    participant: Dict[str, Any],
) -> Dict[str, Any]:
    if not observation:
        return {
            "selected": False,
            "seven_day_elapsed": False,
            "checkins_recorded": 0,
            "completed": False,
            "helpfulness_rating": None,
            "completed_within_14_day_window": False,
        }
    started = dt.date.fromisoformat(str(observation["started_on"]))
    review_on = dt.date.fromisoformat(str(observation["review_on"]))
    closed_text = observation.get("closed_on")
    closed = dt.date.fromisoformat(str(closed_text)) if closed_text else None
    enrolled = dt.date.fromisoformat(participant["enrolled_on"])
    ends = dt.date.fromisoformat(participant["ends_on"])
    unique_checkins = {
        row.get("date")
        for row in observation.get("checkins") or []
        if row.get("date") and row.get("status") in {"done", "not_today"}
    }
    return {
        "selected": True,
        "seven_day_elapsed": bool(closed and closed >= review_on and (closed - started).days >= OBSERVATION_DAYS),
        "checkins_recorded": len(unique_checkins),
        "completed": bool(closed and observation.get("decision") == "reviewed"),
        "helpfulness_rating": observation.get("helpfulness_rating"),
        "completed_within_14_day_window": bool(
            closed and started >= enrolled and closed <= ends
        ),
    }


def _eligible_observation(
    history: Iterable[Dict[str, Any]], participant: Dict[str, Any]
) -> Dict[str, Any] | None:
    enrolled = dt.date.fromisoformat(participant["enrolled_on"])
    candidates = []
    for row in history:
        try:
            started = dt.date.fromisoformat(str(row.get("started_on")))
        except (TypeError, ValueError):
            continue
        if started < enrolled:
            continue
        candidates.append(row)
    return max(candidates, key=lambda row: str(row.get("closed_on") or ""), default=None)


def _qualification_reasons(
    *,
    real_sources: list[str],
    real_data_attested: bool,
    observation: Dict[str, Any] | None,
    summary: Dict[str, Any],
) -> list[str]:
    reasons: list[str] = []
    if not real_data_attested:
        reasons.append("real_personal_data_attestation_required")
    if not real_sources:
        reasons.append("real_local_data_required")
    if not observation:
        reasons.append("completed_observation_required")
        return reasons
    evidence = observation.get("evidence") or {}
    if not (evidence.get("date") and evidence.get("quote")):
        reasons.append("dated_evidence_required")
    if evidence.get("causal_interpretation") is not False:
        reasons.append("non_causal_observation_required")
    if not is_safe_observation_action(str(observation.get("action") or "")):
        reasons.append("non_diagnostic_action_required")
    if not summary["completed"]:
        reasons.append("review_completion_required")
    if not summary["seven_day_elapsed"]:
        reasons.append("seven_day_elapsed_required")
    if summary["checkins_recorded"] < MIN_CHECKINS:
        reasons.append("five_checkins_required")
    if not summary["completed_within_14_day_window"]:
        reasons.append("fourteen_day_window_required")
    rating = summary.get("helpfulness_rating")
    if rating not in {1, 2, 3, 4, 5}:
        reasons.append("helpfulness_rating_required")
    return reasons


def _phase(
    participant: Dict[str, Any] | None,
    real_sources: list[str],
    active: Dict[str, Any] | None,
    complete: bool,
) -> str:
    if not participant:
        return "not_enrolled"
    if participant.get("withdrawn_on"):
        return "withdrawn"
    if complete:
        return "completed"
    if not real_sources:
        return "needs_real_data"
    if not active:
        return "needs_observation"
    return "review_due" if active.get("status") == "review_due" else "observing"


def get_pilot_status(
    data_sources: Dict[str, Any],
    action_loop: Dict[str, Any],
    history: Iterable[Dict[str, Any]],
    *,
    today: dt.date | None = None,
) -> Dict[str, Any]:
    """Build local progress plus a strictly de-identified proof payload."""
    participant = _load_state().get("participant")
    real_sources = _real_sources(data_sources)
    active = action_loop.get("active")
    if not participant:
        return {
            "phase": "not_enrolled",
            "participant": None,
            "progress": {
                "consent": False,
                "real_local_data": bool(real_sources),
                "observation_selected": bool(active),
                "seven_day_elapsed": False,
                "checkins_recorded": int((active or {}).get("recorded_days") or 0),
                "helpfulness_recorded": False,
            },
            "proof_ready": False,
            "target": {"participants": TARGET_PARTICIPANTS, "minimum_helpful": 2},
            "privacy": {"storage": "local_only", "identity_collected": False, "raw_data_exported": False},
        }
    observation = _eligible_observation(history, participant)
    summary = _observation_summary(observation, participant)
    consent = participant.get("consent") or {}
    real_data_attested = bool(
        consent.get("version") == CONSENT_VERSION
        and consent.get("real_personal_data") is True
    )
    reasons = _qualification_reasons(
        real_sources=real_sources,
        real_data_attested=real_data_attested,
        observation=observation,
        summary=summary,
    )
    withdrawn = bool(participant.get("withdrawn_on"))
    complete = not reasons and not withdrawn
    rating = summary.get("helpfulness_rating")
    proof = None if withdrawn else {
        "schema": "vitaside-pilot-proof/1.0",
        "participant_id": participant["id"],
        "pilot": {
            "enrolled_on": participant["enrolled_on"],
            "ends_on": participant["ends_on"],
            "completed_within_14_day_window": summary["completed_within_14_day_window"],
        },
        "data": {
            "real_local_data": bool(real_sources),
            "participant_attested_real_data": real_data_attested,
            "real_sources": real_sources,
            "raw_health_data_included": False,
        },
        "observation": summary,
        "privacy": {
            "local_processing": True,
            "cloud_transfer": False,
            "raw_health_data_exported": False,
            "paths_exported": False,
        },
        "safety": {
            "evidence_gated": bool(observation and (observation.get("evidence") or {}).get("date") and (observation.get("evidence") or {}).get("quote")),
            "causal_interpretation": False,
            "diagnostic_recommendation": False,
            "medication_change": False,
        },
        "qualification": {
            "participant_complete": complete,
            "helpful": bool(isinstance(rating, int) and rating >= HELPFUL_RATING),
            "reasons": reasons,
        },
        "generated_at": _now(),
    }
    current = _today(today)
    active_recorded = int((active or {}).get("recorded_days") or 0)
    return {
        "phase": _phase(participant, real_sources, active, complete),
        "participant": {
            "id": participant["id"],
            "enrolled_on": participant["enrolled_on"],
            "ends_on": participant["ends_on"],
            "days_remaining": max(0, (dt.date.fromisoformat(participant["ends_on"]) - current).days),
            "withdrawn_on": participant.get("withdrawn_on"),
        },
        "progress": {
            "consent": True,
            "real_local_data": bool(real_sources),
            "observation_selected": bool(active or observation),
            "seven_day_elapsed": summary["seven_day_elapsed"],
            "checkins_recorded": summary["checkins_recorded"] if observation else active_recorded,
            "helpfulness_recorded": summary.get("helpfulness_rating") in {1, 2, 3, 4, 5},
        },
        "proof_ready": complete,
        "proof": proof,
        "target": {"participants": TARGET_PARTICIPANTS, "minimum_helpful": 2},
        "privacy": {"storage": "local_only", "identity_collected": False, "raw_data_exported": False},
    }


def get_pilot_evidence(
    data_sources: Dict[str, Any],
    action_loop: Dict[str, Any],
    history: Iterable[Dict[str, Any]],
) -> Dict[str, Any]:
    """Return proof only after every participant-level criterion is satisfied."""
    status = get_pilot_status(data_sources, action_loop, history)
    if not status.get("proof_ready"):
        raise ValueError("Pilot proof is not ready")
    return status["proof"]
