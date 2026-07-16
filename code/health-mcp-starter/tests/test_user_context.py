"""Private local context persistence and mutation behavior."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

import user_context as uc


@pytest.fixture
def isolated_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    data_dir = tmp_path / "private-context"
    context_path = data_dir / "user_context.json"
    monkeypatch.setattr(uc, "DATA_DIR", data_dir)
    monkeypatch.setattr(uc, "CONTEXT_PATH", context_path)
    return context_path


def test_context_round_trip_is_atomic_and_private(isolated_store: Path):
    saved = uc.save_context({"profile": {"display_name": "Ada"}})
    loaded = uc.load_context()

    assert loaded["profile"]["display_name"] == "Ada"
    assert saved["updated_at"]
    assert list(isolated_store.parent.glob(".user_context.json.*")) == []
    if os.name == "posix":
        assert isolated_store.stat().st_mode & 0o777 == 0o600
        assert isolated_store.parent.stat().st_mode & 0o777 == 0o700


def test_invalid_json_is_quarantined_without_returning_its_path(isolated_store: Path):
    isolated_store.parent.mkdir(parents=True)
    isolated_store.write_text("{broken", encoding="utf-8")

    recovered = uc.load_context()

    assert recovered["storage_recovery"] == "invalid_json_quarantined"
    assert "recovered_from" not in recovered
    assert isolated_store.with_suffix(".broken.json").is_file()


def test_context_mutations_are_bounded_and_normalized(isolated_store: Path):
    profile = uc.update_profile({"main_goal": "Understand sleep"})
    assert profile["profile"]["source"] == "manual"

    updated = uc.replace_list("conditions", [{"name": "Migraine", "notes": ""}])
    assert updated["conditions"][0]["name"] == "Migraine"
    assert updated["conditions"][0]["source"] == "manual"
    assert "notes" not in updated["conditions"][0]

    logged = uc.add_manual_log({"text": "Headache after lunch"})
    log_id = logged["manual_logs"][0]["id"]
    assert logged["manual_logs"][0]["source"] == "manual"
    assert uc.delete_manual_log(log_id)["manual_logs"] == []


def test_context_rejects_unbounded_lists_and_payloads(isolated_store: Path, monkeypatch: pytest.MonkeyPatch):
    with pytest.raises(ValueError, match="maximum is 200"):
        uc.replace_list("goals", [{"title": str(index)} for index in range(201)])

    monkeypatch.setattr(uc, "MAX_CONTEXT_BYTES", 100)
    with pytest.raises(ValueError, match="exceeds"):
        uc.save_context({"profile": {"doctor_notes": "x" * 200}})
