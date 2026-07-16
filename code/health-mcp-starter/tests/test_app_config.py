"""Configuration should fail early instead of accepting unsafe values."""
from __future__ import annotations

import pytest

from app_config import load_settings


def test_default_settings_are_safe(monkeypatch: pytest.MonkeyPatch):
    for name in (
        "VITASIDE_ENV",
        "VITASIDE_DEBUG_ERRORS",
        "VITASIDE_SKIN_MAX_BYTES",
    ):
        monkeypatch.delenv(name, raising=False)
    settings = load_settings()
    assert settings.environment == "local"
    assert settings.debug_errors is False
    assert settings.skin_max_bytes == 15 * 1024 * 1024


def test_invalid_upload_limit_fails_at_startup(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VITASIDE_SKIN_MAX_BYTES", "unbounded")
    with pytest.raises(ValueError, match="must be an integer"):
        load_settings()


def test_unknown_environment_fails_at_startup(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VITASIDE_ENV", "mystery")
    with pytest.raises(ValueError, match="local, test, or production"):
        load_settings()
