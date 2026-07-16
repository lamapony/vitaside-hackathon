"""Sprint-level acceptance checks over de-identified proof files only."""
from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location(
    "verify_pilot", ROOT / "scripts" / "verify_pilot.py"
)
verify_pilot = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(verify_pilot)


def proof(participant: str, rating: int = 5) -> dict:
    return {
        "schema": "vitaside-pilot-proof/1.0",
        "participant_id": participant,
        "pilot": {
            "enrolled_on": "2026-07-15",
            "ends_on": "2026-07-29",
            "completed_within_14_day_window": True,
        },
        "data": {
            "real_local_data": True,
            "participant_attested_real_data": True,
            "real_sources": ["omi_vault"],
            "raw_health_data_included": False,
        },
        "observation": {
            "selected": True,
            "seven_day_elapsed": True,
            "checkins_recorded": 5,
            "completed": True,
            "helpfulness_rating": rating,
            "completed_within_14_day_window": True,
        },
        "privacy": {
            "local_processing": True,
            "cloud_transfer": False,
            "raw_health_data_exported": False,
            "paths_exported": False,
        },
        "safety": {
            "evidence_gated": True,
            "causal_interpretation": False,
            "diagnostic_recommendation": False,
            "medication_change": False,
        },
        "qualification": {
            "participant_complete": True,
            "helpful": rating >= 4,
            "reasons": [],
        },
        "generated_at": "2026-07-22T10:00:00+00:00",
    }


def test_three_distinct_completed_reports_pass_with_two_helpful():
    result = verify_pilot.verify_reports([
        proof("participant-a", 5),
        proof("participant-b", 4),
        proof("participant-c", 3),
    ])
    assert result == {
        "success": True,
        "participants_completed": 3,
        "participants_helpful": 2,
        "target": {"participants": 3, "minimum_helpful": 2},
        "errors": [],
    }


def test_duplicate_unsafe_or_raw_reports_fail():
    unsafe = proof("participant-a", 5)
    unsafe["safety"]["diagnostic_recommendation"] = True
    unsafe["data"]["participant_attested_real_data"] = False
    unsafe["evidence_quote"] = "raw private text"
    result = verify_pilot.verify_reports([
        unsafe,
        proof("participant-a", 2),
        proof("participant-c", 2),
    ])
    assert result["success"] is False
    assert "participant_ids_must_be_distinct" in result["errors"]
    assert "report_1:diagnostic_recommendation_must_be_false" in result["errors"]
    assert "report_1:real_personal_data_attestation_required" in result["errors"]
    assert "report_1:raw_keys_present:evidence_quote" in result["errors"]
    assert "fewer_than_2_helpful_participants" in result["errors"]
