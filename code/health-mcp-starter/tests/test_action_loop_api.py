"""HTTP contract for the local action-loop lifecycle."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

import action_loop
import data_sources
import pilot_protocol


ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def api_mod():
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("vitaside_action_loop_api", ROOT / "api_server.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def client(api_mod, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(action_loop, "ACTION_LOOP_PATH", tmp_path / "local" / "action_loop.json")
    monkeypatch.setattr(pilot_protocol, "PILOT_PATH", tmp_path / "local" / "pilot.json")
    demo_vault = api_mod.ROOT / "demo-data" / "vault"
    monkeypatch.setattr(api_mod.vita, "_resolve_vault", lambda: demo_vault)
    monkeypatch.setattr(api_mod.vita, "_DEMO_VAULT", demo_vault)
    monkeypatch.setattr(api_mod.vita, "_scan_omi", lambda *_args, **_kwargs: [{"date": "2026-07-12"}])
    monkeypatch.setattr(data_sources, "find_apple_export", lambda _vault: None)
    monkeypatch.setattr(data_sources, "find_google_export", lambda _vault: None)
    monkeypatch.setattr(api_mod.vita, "get_actionable_briefing", lambda: {
        "top_insights": [{
            "headline": "Stress was followed by poorer sleep",
            "detail": "Observed on personal exposure and control days.",
            "action": "Try a short wind-down and note what follows.",
            "evidence_date": "2026-07-12",
            "evidence_quote": "Felt wired after meetings and slept badly.",
            "evidence_parser_confidence": 0.9,
            "high_confidence_insight": True,
            "causal_interpretation": False,
        }]
    })
    return TestClient(api_mod.app)


def test_action_loop_http_lifecycle(client: TestClient):
    recommendation = client.get("/api/action-loop")
    assert recommendation.status_code == 200
    assert recommendation.json()["recommendation"]["eligible"] is True
    assert recommendation.json()["privacy"]["cloud_sync"] is False

    started = client.post(
        "/api/action-loop/start", headers={"Origin": "http://127.0.0.1:5173"}
    )
    assert started.status_code == 200
    assert started.json()["active"]["status"] == "active"

    checked = client.post(
        "/api/action-loop/check-in",
        headers={"Origin": "http://127.0.0.1:5173"},
        json={"status": "done"},
    )
    assert checked.status_code == 200
    assert checked.json()["active"]["today_checkin"]["status"] == "done"


def test_action_loop_mutations_keep_local_origin_boundary(client: TestClient):
    response = client.post(
        "/api/action-loop/start", headers={"Origin": "https://attacker.example"}
    )
    assert response.status_code == 403
    assert response.json()["error"] == "untrusted_origin"


def test_action_loop_rating_rejects_boolean(client: TestClient):
    response = client.post(
        "/api/action-loop/close",
        headers={"Origin": "http://localhost:5173"},
        json={"helpfulness_rating": True},
    )
    assert response.status_code == 422


def test_pilot_http_enrollment_requires_consent_and_never_counts_demo(client: TestClient):
    rejected = client.post(
        "/api/pilot/enroll",
        headers={"Origin": "http://localhost:5173"},
        json={
            "local_health_data": True,
            "real_personal_data": True,
            "summary_export": False,
            "non_diagnostic": True,
        },
    )
    assert rejected.status_code == 400

    enrolled = client.post(
        "/api/pilot/enroll",
        headers={"Origin": "http://localhost:5173"},
        json={
            "local_health_data": True,
            "real_personal_data": True,
            "summary_export": True,
            "non_diagnostic": True,
        },
    )
    assert enrolled.status_code == 200
    assert enrolled.json()["phase"] == "needs_real_data"
    assert enrolled.json()["participant"]["id"]
    assert enrolled.json()["progress"]["real_local_data"] is False
    assert client.get("/api/pilot/evidence").status_code == 400


def test_action_loop_routes_are_in_openapi(api_mod):
    paths = api_mod.app.openapi()["paths"]
    assert "/api/action-loop" in paths
    assert "/api/action-loop/start" in paths
    assert "/api/action-loop/check-in" in paths
    assert "/api/action-loop/close" in paths
    assert "/api/pilot" in paths
    assert "/api/pilot/enroll" in paths
    assert "/api/pilot/withdraw" in paths
    assert "/api/pilot/evidence" in paths
    assert "/api/pilot/reminders.ics" in paths


def test_pilot_status_does_not_read_health_sources_before_consent(
    api_mod, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(pilot_protocol, "PILOT_PATH", tmp_path / "local" / "pilot.json")

    def unexpected_scan(*_args, **_kwargs):
        raise AssertionError("health data scanned before pilot consent")

    monkeypatch.setattr(api_mod.vita, "_scan_omi", unexpected_scan)
    response = TestClient(api_mod.app).get("/api/pilot")
    assert response.status_code == 200
    assert response.json()["phase"] == "not_enrolled"


def test_pilot_reminders_require_consent_and_an_active_observation(
    api_mod, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(pilot_protocol, "PILOT_PATH", tmp_path / "local" / "pilot.json")
    monkeypatch.setattr(action_loop, "ACTION_LOOP_PATH", tmp_path / "local" / "action_loop.json")
    client = TestClient(api_mod.app)
    assert client.get("/api/pilot/reminders.ics").status_code == 400

    pilot_protocol.enroll_participant(
        local_health_data=True,
        real_personal_data=True,
        summary_export=True,
        non_diagnostic=True,
    )
    assert client.get("/api/pilot/reminders.ics").status_code == 400


def test_pilot_reminders_download_contains_no_observation_content(client: TestClient):
    enrolled = client.post(
        "/api/pilot/enroll",
        headers={"Origin": "http://localhost:5173"},
        json={
            "local_health_data": True,
            "real_personal_data": True,
            "summary_export": True,
            "non_diagnostic": True,
        },
    )
    assert enrolled.status_code == 200
    assert client.post(
        "/api/action-loop/start", headers={"Origin": "http://localhost:5173"}
    ).status_code == 200

    reminders = client.get("/api/pilot/reminders.ics")
    assert reminders.status_code == 200
    assert reminders.headers["content-type"].startswith("text/calendar")
    assert reminders.headers["cache-control"] == "no-store"
    assert reminders.text.count("BEGIN:VEVENT") == 8
    assert "Private daily check-in" in reminders.text
    assert "Try a short wind-down" not in reminders.text
    assert "Felt wired after meetings" not in reminders.text
