"""Local API security boundaries: CSRF, path containment, and upload limits."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def api_mod():
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("vitaside_api_security", ROOT / "api_server.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_untrusted_browser_origin_cannot_mutate(api_mod):
    client = TestClient(api_mod.app)
    response = client.post(
        "/api/analyze-skin-photo",
        headers={"Origin": "https://attacker.example"},
        files={"file": ("photo.jpg", b"not-an-image", "image/jpeg")},
        data={"user_consent": "true"},
    )
    assert response.status_code == 403
    assert response.json()["error"] == "untrusted_origin"


def test_local_browser_origin_reaches_validation(api_mod):
    client = TestClient(api_mod.app)
    response = client.post(
        "/api/analyze-skin-photo",
        headers={"Origin": "http://127.0.0.1:5199"},
        files={"file": ("photo.jpg", b"not-an-image", "image/jpeg")},
        data={"user_consent": "false"},
    )
    assert response.status_code == 400
    assert response.json()["error"] == "user_consent is required"


def test_report_path_rejects_sibling_prefix_escape(api_mod, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    output = tmp_path / "out"
    sibling = tmp_path / "out-private"
    output.mkdir()
    sibling.mkdir()
    secret = sibling / "secret.html"
    secret.write_text("private", encoding="utf-8")
    monkeypatch.setattr(api_mod, "ROOT", tmp_path)

    assert api_mod._resolve_report_path("../out-private/secret.html") is None


def test_skin_upload_limit_is_enforced_while_streaming(api_mod, monkeypatch: pytest.MonkeyPatch):
    client = TestClient(api_mod.app)
    monkeypatch.setattr(api_mod, "_SKIN_MAX_BYTES", 4)
    response = client.post(
        "/api/analyze-skin-photo",
        files={"file": ("photo.jpg", b"12345", "image/jpeg")},
        data={"user_consent": "true"},
    )
    assert response.status_code == 400
    assert response.json()["error"].startswith("file too large")


def test_health_is_correlatable_without_exposing_local_paths(api_mod):
    client = TestClient(api_mod.app)
    response = client.get("/api/health", headers={"X-Request-ID": "test-request-42"})
    payload = response.json()

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "test-request-42"
    assert payload["instance_id"] == api_mod.INSTANCE_ID
    assert "root" not in payload
    assert "demo_vault" not in payload
    assert str(api_mod.ROOT) not in response.text


def test_readiness_reports_missing_required_local_state(api_mod, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OMI_VAULT_PATH", str(tmp_path / "missing-vault"))
    monkeypatch.setenv("VITASIDE_MANIFEST", str(tmp_path / "missing-manifest.yaml"))
    response = TestClient(api_mod.app).get("/api/ready")

    assert response.status_code == 503
    assert response.json() == {
        "ok": False,
        "status": "not_ready",
        "checks": {"vault": False, "manifest": False},
    }


def test_handler_errors_hide_paths_and_return_trace_id(api_mod, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(api_mod, "SETTINGS", replace(api_mod.SETTINGS, debug_errors=False))

    def fail():
        raise RuntimeError("private file /Users/alice/health.md")

    response = api_mod._with_error(fail)
    payload = json.loads(response.body)
    assert response.status_code == 500
    assert payload["error"] == "internal_error"
    assert payload["error_id"]
    assert "/Users/alice" not in response.body.decode("utf-8")
