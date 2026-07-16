#!/usr/bin/env python3
"""Verify three de-identified VitaSide field-pilot proof files."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Iterable


EXPECTED_SCHEMA = "vitaside-pilot-proof/1.0"
TARGET_PARTICIPANTS = 3
MINIMUM_HELPFUL = 2
FORBIDDEN_RAW_KEYS = {
    "action",
    "excerpt",
    "headline",
    "note",
    "quote",
    "reflection",
    "resolved_path",
    "vault_path",
}
FORBIDDEN_RAW_SUFFIXES = ("_action", "_excerpt", "_headline", "_note", "_quote", "_reflection")


def _walk_keys(value: Any) -> Iterable[str]:
    if isinstance(value, dict):
        for key, child in value.items():
            yield str(key)
            yield from _walk_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_keys(child)


def _is_forbidden_raw_key(key: str) -> bool:
    return key in FORBIDDEN_RAW_KEYS or key.endswith(FORBIDDEN_RAW_SUFFIXES)


def verify_reports(reports: list[dict[str, Any]]) -> dict[str, Any]:
    """Return a deterministic sprint verdict without accessing health data."""
    errors: list[str] = []
    if len(reports) != TARGET_PARTICIPANTS:
        errors.append(f"expected_{TARGET_PARTICIPANTS}_reports")

    participant_ids = [str(report.get("participant_id") or "") for report in reports]
    if any(not participant_id for participant_id in participant_ids):
        errors.append("participant_id_required")
    if len(set(participant_ids)) != len(participant_ids):
        errors.append("participant_ids_must_be_distinct")

    helpful = 0
    completed = 0
    for index, report in enumerate(reports, start=1):
        prefix = f"report_{index}"
        if report.get("schema") != EXPECTED_SCHEMA:
            errors.append(f"{prefix}:invalid_schema")

        qualification = report.get("qualification") or {}
        data = report.get("data") or {}
        observation = report.get("observation") or {}
        pilot = report.get("pilot") or {}
        privacy = report.get("privacy") or {}
        safety = report.get("safety") or {}

        complete = qualification.get("participant_complete") is True
        if complete:
            completed += 1
        else:
            errors.append(f"{prefix}:participant_incomplete")
        if qualification.get("reasons") != []:
            errors.append(f"{prefix}:qualification_reasons_present")

        if data.get("real_local_data") is not True or not data.get("real_sources"):
            errors.append(f"{prefix}:real_local_data_required")
        if data.get("participant_attested_real_data") is not True:
            errors.append(f"{prefix}:real_personal_data_attestation_required")
        if data.get("raw_health_data_included") is not False:
            errors.append(f"{prefix}:raw_health_data_included")

        if observation.get("completed") is not True:
            errors.append(f"{prefix}:observation_incomplete")
        if observation.get("seven_day_elapsed") is not True:
            errors.append(f"{prefix}:seven_day_not_elapsed")
        if int(observation.get("checkins_recorded") or 0) < 5:
            errors.append(f"{prefix}:fewer_than_five_checkins")
        if pilot.get("completed_within_14_day_window") is not True:
            errors.append(f"{prefix}:outside_fourteen_day_window")
        rating = observation.get("helpfulness_rating")
        if not isinstance(rating, int) or rating not in {1, 2, 3, 4, 5}:
            errors.append(f"{prefix}:invalid_helpfulness_rating")
        elif rating >= 4 and qualification.get("helpful") is True:
            helpful += 1

        if privacy.get("local_processing") is not True:
            errors.append(f"{prefix}:local_processing_required")
        for key in ("cloud_transfer", "raw_health_data_exported", "paths_exported"):
            if privacy.get(key) is not False:
                errors.append(f"{prefix}:{key}_must_be_false")

        if safety.get("evidence_gated") is not True:
            errors.append(f"{prefix}:evidence_gate_required")
        for key in ("causal_interpretation", "diagnostic_recommendation", "medication_change"):
            if safety.get(key) is not False:
                errors.append(f"{prefix}:{key}_must_be_false")

        raw_keys = sorted({key for key in _walk_keys(report) if _is_forbidden_raw_key(key)})
        if raw_keys:
            errors.append(f"{prefix}:raw_keys_present:{','.join(raw_keys)}")

    if helpful < MINIMUM_HELPFUL:
        errors.append(f"fewer_than_{MINIMUM_HELPFUL}_helpful_participants")

    return {
        "success": not errors,
        "participants_completed": completed,
        "participants_helpful": helpful,
        "target": {
            "participants": TARGET_PARTICIPANTS,
            "minimum_helpful": MINIMUM_HELPFUL,
        },
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify exactly three VitaSide privacy-safe pilot proof JSON files."
    )
    parser.add_argument("reports", nargs="+", type=Path)
    args = parser.parse_args(argv)

    reports: list[dict[str, Any]] = []
    try:
        for path in args.reports:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                raise ValueError(f"{path}: proof must be a JSON object")
            reports.append(payload)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"success": False, "errors": [str(exc)]}, indent=2))
        return 1

    result = verify_reports(reports)
    print(json.dumps(result, indent=2))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    sys.exit(main())
