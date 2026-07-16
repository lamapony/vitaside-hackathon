"""Negative privacy-contract tests for every outbound Azure operation."""
from __future__ import annotations

import copy

import azure_contract as ac


def _payload() -> dict:
    return {
        "contract_version": ac.CONTRACT_VERSION,
        "consent": {"granted": True},
        "request": {"operation": "share_report"},
        "local_summary": {"temporal_correlations": []},
    }


def test_validate_outbound_accepts_minimized_consented_payload():
    assert ac.validate_outbound(_payload()) == []


def test_validate_outbound_requires_consent():
    payload = _payload()
    payload["consent"]["granted"] = False
    assert "consent not granted" in ac.validate_outbound(payload)


def test_validate_outbound_rejects_markdown_source_name():
    payload = _payload()
    payload["local_summary"]["source"] = "private-health-note.md"
    violations = ac.validate_outbound(payload)
    assert "forbidden token in payload: .md" in violations


def test_validate_outbound_rejects_absolute_user_path():
    payload = _payload()
    payload["request"]["prompt_hint"] = "/Users/alice/Health/private.json"
    violations = ac.validate_outbound(payload)
    assert "forbidden token in payload: /users/" in violations


def test_validate_outbound_rejects_oversized_excerpt():
    payload = copy.deepcopy(_payload())
    payload["local_summary"]["temporal_correlations"] = [
        {"sample_citation": {"excerpt": "x" * (ac.DEFAULT_MAX_EXCERPT + 21)}}
    ]
    assert "excerpt too long in correlation" in ac.validate_outbound(payload)
