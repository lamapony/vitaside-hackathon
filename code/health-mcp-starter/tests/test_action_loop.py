"""Evidence, privacy, cadence, and safety invariants for the action loop."""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

import pytest

import action_loop as loop


@pytest.fixture()
def isolated_loop(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "private" / "action_loop.json"
    monkeypatch.setattr(loop, "ACTION_LOOP_PATH", path)
    return path


def briefing(*, low_quality: bool = False, action: str = "Try a short wind-down and note what follows."):
    return {
        "top_insights": [{
            "headline": "Stress was followed by poorer sleep",
            "detail": "Observed on 8 exposure days versus 20 control days.",
            "action": action,
            "evidence_date": "2026-07-12",
            "evidence_quote": "Felt wired after meetings and slept badly.",
            "evidence_parser_confidence": 0.91,
            "low_quality_evidence": low_quality,
            "high_confidence_insight": True,
            "causal_interpretation": False,
        }]
    }


def test_recommendation_requires_readable_dated_evidence_and_reversible_action():
    ready = loop.build_recommendation(briefing())
    assert ready["eligible"] is True
    assert ready["evidence"]["causal_interpretation"] is False
    assert ready["evidence"]["date"] == "2026-07-12"

    low_quality = loop.build_recommendation(briefing(low_quality=True))
    assert low_quality["eligible"] is False
    assert "low parser confidence" in low_quality["reason"]

    clinical = loop.build_recommendation(briefing(action="Increase dose and track sleep."))
    assert clinical["eligible"] is False
    assert "Clinical or medication changes" in clinical["reason"]

    missing_citation = loop.build_recommendation({"top_insights": [{"action": "Track sleep."}]})
    assert missing_citation["eligible"] is False

    second_is_ready = loop.build_recommendation({
        "top_insights": [
            briefing(low_quality=True)["top_insights"][0],
            {
                **briefing()["top_insights"][0],
                "headline": "A second supported personal pattern",
                "action": "Add a short wind-down and note what follows.",
            },
        ]
    })
    assert second_is_ready["eligible"] is True
    assert second_is_ready["headline"] == "A second supported personal pattern"


def test_seven_day_loop_is_atomic_private_and_idempotent_per_day(isolated_loop: Path):
    start_day = dt.date(2026, 7, 8)
    started = loop.start_recommendation(briefing(), today=start_day)

    assert started["active"]["day_number"] == 1
    assert started["active"]["review_on"] == "2026-07-15"
    assert started["cadence"] == {"check_in": "daily", "review_after_days": 7}
    assert started["privacy"] == {
        "storage": "local_only",
        "cloud_sync": False,
        "path_exposed": False,
    }
    assert isolated_loop.exists()
    assert list(isolated_loop.parent.glob(".action_loop.json.*")) == []
    if os.name == "posix":
        assert isolated_loop.stat().st_mode & 0o777 == 0o600
        assert isolated_loop.parent.stat().st_mode & 0o777 == 0o700

    loop.record_check_in(briefing(), "done", today=start_day)
    corrected = loop.record_check_in(briefing(), "not_today", today=start_day)
    assert corrected["active"]["recorded_days"] == 1
    assert corrected["active"]["completed_days"] == 0
    assert corrected["active"]["today_checkin"]["status"] == "not_today"

    next_day = loop.record_check_in(
        briefing(), "done", note="Short wind-down completed.", today=start_day + dt.timedelta(days=1)
    )
    assert next_day["active"]["recorded_days"] == 2
    assert next_day["active"]["completed_days"] == 1

    due = loop.get_action_loop(briefing(), today=start_day + dt.timedelta(days=7))
    assert due["active"]["status"] == "review_due"
    assert due["active"]["day_number"] == 7

    closed = loop.close_observation(
        briefing(), decision="reviewed", reflection="Useful to discuss, not proof.",
        helpfulness_rating=5,
        today=start_day + dt.timedelta(days=7),
    )
    assert closed["active"] is None
    assert closed["history_count"] == 1
    assert closed["recommendation"]["eligible"] is True
    assert loop.get_observation_history()[0]["helpfulness_rating"] == 5


def test_check_in_rejects_unbounded_or_invalid_input(isolated_loop: Path):
    loop.start_recommendation(briefing(), today=dt.date(2026, 7, 8))
    with pytest.raises(ValueError, match="status"):
        loop.record_check_in(briefing(), "better", today=dt.date(2026, 7, 8))
    with pytest.raises(ValueError, match="280"):
        loop.record_check_in(briefing(), "done", note="x" * 281, today=dt.date(2026, 7, 8))
    with pytest.raises(ValueError, match="between 1 and 5"):
        loop.close_observation(briefing(), helpfulness_rating=6, today=dt.date(2026, 7, 15))
    with pytest.raises(ValueError, match="between 1 and 5"):
        loop.close_observation(briefing(), helpfulness_rating=True, today=dt.date(2026, 7, 15))


def test_disclaimer_rejects_diagnostic_and_treatment_claims():
    text = loop.DISCLAIMER.lower()
    assert "not a diagnosis" in text
    assert "not a" in text and "treatment recommendation" in text
    assert "do not change medication" in text
