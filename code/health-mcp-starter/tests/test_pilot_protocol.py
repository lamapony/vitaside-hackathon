"""Consent, evidence, privacy, and timing invariants for the field pilot."""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import pytest

import action_loop as loop
import pilot_protocol as pilot


@pytest.fixture()
def isolated_pilot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    pilot_path = tmp_path / "private" / "pilot.json"
    action_path = tmp_path / "private" / "action_loop.json"
    monkeypatch.setattr(pilot, "PILOT_PATH", pilot_path)
    monkeypatch.setattr(loop, "ACTION_LOOP_PATH", action_path)
    return pilot_path, action_path


def briefing():
    return {
        "top_insights": [{
            "headline": "Private headline that must not be exported",
            "detail": "Private detail that must not be exported",
            "action": "Try a short wind-down and note what follows.",
            "evidence_date": "2026-07-01",
            "evidence_quote": "PRIVATE QUOTE must never leave this machine",
            "evidence_parser_confidence": 0.94,
            "high_confidence_insight": True,
            "causal_interpretation": False,
        }]
    }


def source_snapshot(*, real: bool) -> dict:
    return {
        "data_mode": "explicit" if real else "demo",
        "vault_path": "/very/private/health/vault",
        "sources": [{
            "id": "omi_vault",
            "status": "connected" if real else "demo",
            "resolved_path": "/very/private/health/vault",
            "stats": {"scoped_parseable": 12 if real else 0},
        }],
    }


def enroll(day: dt.date) -> dict:
    return pilot.enroll_participant(
        local_health_data=True,
        real_personal_data=True,
        summary_export=True,
        non_diagnostic=True,
        today=day,
    )


def complete_observation(day: dt.date, rating: int = 5) -> None:
    loop.start_recommendation(briefing(), today=day)
    for offset in range(5):
        loop.record_check_in(
            briefing(),
            "done" if offset < 4 else "not_today",
            note="PRIVATE CHECK-IN NOTE",
            today=day + dt.timedelta(days=offset),
        )
    loop.close_observation(
        briefing(),
        decision="reviewed",
        reflection="PRIVATE REFLECTION",
        helpfulness_rating=rating,
        today=day + dt.timedelta(days=7),
    )


def status(day: dt.date, *, real: bool) -> dict:
    action = loop.get_action_loop(briefing(), today=day)
    return pilot.get_pilot_status(
        source_snapshot(real=real),
        action,
        loop.get_observation_history(),
        today=day,
    )


def test_enrollment_requires_all_consent_and_uses_private_storage(isolated_pilot):
    pilot_path, _ = isolated_pilot
    assert pilot.has_active_pilot_consent() is False
    with pytest.raises(ValueError, match="real-data attestations"):
        pilot.enroll_participant(
            local_health_data=True,
            real_personal_data=True,
            summary_export=False,
            non_diagnostic=True,
            today=dt.date(2026, 7, 15),
        )

    participant = enroll(dt.date(2026, 7, 15))
    assert len(participant["id"]) == 16
    assert participant["ends_on"] == "2026-07-29"
    stored = json.loads(pilot_path.read_text(encoding="utf-8"))
    assert stored["participant"]["consent"]["non_diagnostic"] is True
    assert stored["participant"]["consent"]["real_personal_data"] is True
    assert pilot.has_active_pilot_consent() is True
    if os.name == "posix":
        assert pilot_path.stat().st_mode & 0o777 == 0o600
        assert pilot_path.parent.stat().st_mode & 0o777 == 0o700


def test_demo_data_never_qualifies(isolated_pilot):
    day = dt.date(2026, 7, 15)
    enroll(day)
    complete_observation(day)
    result = status(day + dt.timedelta(days=7), real=False)
    assert result["proof_ready"] is False
    assert result["phase"] == "needs_real_data"
    assert "real_local_data_required" in result["proof"]["qualification"]["reasons"]

    disguised_demo = source_snapshot(real=True)
    disguised_demo["data_mode"] = "explicit"
    disguised_demo["sources"][0]["resolved_path"] = str(pilot.DEMO_VAULT_PATH)
    disguised = pilot.get_pilot_status(
        disguised_demo,
        loop.get_action_loop(briefing(), today=day + dt.timedelta(days=7)),
        loop.get_observation_history(),
        today=day + dt.timedelta(days=7),
    )
    assert disguised["progress"]["real_local_data"] is False


def test_completed_proof_is_deidentified_and_privacy_safe(isolated_pilot):
    day = dt.date(2026, 7, 15)
    participant = enroll(day)
    complete_observation(day, rating=5)
    result = status(day + dt.timedelta(days=7), real=True)

    assert result["phase"] == "completed"
    assert result["proof_ready"] is True
    proof = result["proof"]
    assert proof["participant_id"] == participant["id"]
    assert proof["data"]["participant_attested_real_data"] is True
    assert proof["observation"]["seven_day_elapsed"] is True
    assert proof["observation"]["checkins_recorded"] == 5
    assert proof["qualification"] == {
        "participant_complete": True,
        "helpful": True,
        "reasons": [],
    }
    assert proof["privacy"]["cloud_transfer"] is False

    serialized = json.dumps(proof, ensure_ascii=False)
    for private_value in (
        "PRIVATE QUOTE",
        "PRIVATE CHECK-IN NOTE",
        "PRIVATE REFLECTION",
        "Private headline",
        "Try a short wind-down",
        "/very/private/health/vault",
        "resolved_path",
        "vault_path",
    ):
        assert private_value not in serialized


def test_early_or_sparse_observation_cannot_generate_proof(isolated_pilot):
    day = dt.date(2026, 7, 15)
    enroll(day)
    loop.start_recommendation(briefing(), today=day)
    loop.record_check_in(briefing(), "done", today=day)
    loop.close_observation(
        briefing(), helpfulness_rating=5, today=day + dt.timedelta(days=2)
    )
    result = status(day + dt.timedelta(days=2), real=True)
    reasons = result["proof"]["qualification"]["reasons"]
    assert "seven_day_elapsed_required" in reasons
    assert "five_checkins_required" in reasons
    with pytest.raises(ValueError, match="not ready"):
        pilot.get_pilot_evidence(
            source_snapshot(real=True),
            loop.get_action_loop(briefing(), today=day + dt.timedelta(days=2)),
            loop.get_observation_history(),
        )


def test_withdrawal_suppresses_shareable_proof(isolated_pilot):
    day = dt.date(2026, 7, 15)
    enroll(day)
    pilot.withdraw_participant(today=day + dt.timedelta(days=1))
    assert pilot.has_active_pilot_consent() is False
    result = status(day + dt.timedelta(days=1), real=True)
    assert result["phase"] == "withdrawn"
    assert result["proof_ready"] is False
    assert result["proof"] is None


def test_calendar_reminders_are_generic_and_contain_no_health_content(isolated_pilot):
    day = dt.date(2026, 7, 15)
    with pytest.raises(ValueError, match="Start a private observation"):
        pilot.build_pilot_calendar({"active": None})

    loop.start_recommendation(briefing(), today=day)
    active = loop.get_action_loop_progress(today=day)
    private_id = active["active"]["id"]
    calendar = pilot.build_pilot_calendar(active)

    assert calendar.count("BEGIN:VEVENT") == 8
    assert "DTSTART;VALUE=DATE:20260715" in calendar
    assert "DTSTART;VALUE=DATE:20260722" in calendar
    assert "SUMMARY:Private daily check-in" in calendar
    assert "SUMMARY:Private observation review" in calendar
    assert "CLASS:PRIVATE" in calendar
    for private_value in (
        private_id,
        "PRIVATE QUOTE",
        "Private headline",
        "Try a short wind-down",
        "PRIVATE CHECK-IN NOTE",
    ):
        assert private_value not in calendar
