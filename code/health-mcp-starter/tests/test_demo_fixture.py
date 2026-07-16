"""Demo generation is repeatable and does not accumulate stale observations."""
from __future__ import annotations

from pathlib import Path

import pytest

import gen_demo_data as demo
import seed_demo_manual_logs as seed


def test_demo_generation_replaces_only_generated_notes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    vault = tmp_path / "vault"
    conversations = vault / "050 Daily Omi" / "Conversations"
    stale = conversations / "2025" / "01" / "2025-01-01.md"
    manual = conversations / "manual.md"
    stale.parent.mkdir(parents=True)
    stale.write_text("---\nsource: omi-demo\n---\nstale", encoding="utf-8")
    manual.write_text("---\nsource: manual\n---\nkeep", encoding="utf-8")
    monkeypatch.setattr(demo, "OUT_VAULT", vault)
    monkeypatch.setattr(demo, "DAYS", 12)
    monkeypatch.setenv("VITASIDE_DEMO_END_DATE", "2026-06-29")

    demo.main()
    first = {
        path.relative_to(vault): path.read_text(encoding="utf-8")
        for path in conversations.rglob("*.md")
    }
    demo.main()
    second = {
        path.relative_to(vault): path.read_text(encoding="utf-8")
        for path in conversations.rglob("*.md")
    }

    assert first == second
    assert not stale.exists()
    assert manual.exists()
    assert any("source: omi-demo" in content for content in second.values())


def test_demo_end_date_validation(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VITASIDE_DEMO_END_DATE", "29-06-2026")
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        demo._end_date()


def test_manual_log_seed_uses_fixture_date(monkeypatch: pytest.MonkeyPatch):
    saved = {}
    monkeypatch.setattr(seed, "load_context", lambda: {"profile": {}, "manual_logs": []})
    monkeypatch.setattr(seed, "save_context", lambda value: saved.update(value) or value)
    monkeypatch.delenv("VITASIDE_DEMO_END_DATE", raising=False)

    assert seed.seed_demo_manual_logs_if_empty() is True
    assert saved["manual_logs"][0]["date"] == "2026-06-27"
    assert saved["manual_logs"][-1]["date"] == "2026-06-15"
