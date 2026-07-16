"""Privacy-safe participant launch and external-state preflight."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


APP = Path(__file__).resolve().parent.parent
REPO = APP.parent.parent
CLI = REPO / "scripts" / "vitaside"


def _vault(tmp_path: Path) -> Path:
    vault = tmp_path / "private-vault"
    notes = vault / "050 Daily Omi" / "Conversations"
    notes.mkdir(parents=True)
    (notes / "private-note.md").write_text("2026-07-15\nPersonal note", encoding="utf-8")
    return vault


def _run_cli(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "VITASIDE_LOCAL_DATA_DIR": str(tmp_path / "private-state"),
    }
    return subprocess.run(
        [str(CLI), "pilot", "--check-only", *args],
        cwd=REPO,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def test_pilot_preflight_accepts_real_external_scope(tmp_path: Path):
    result = _run_cli(tmp_path, str(_vault(tmp_path)))
    assert result.returncode == 0
    assert "Pilot preflight OK" in result.stdout
    assert str(tmp_path) not in result.stdout
    private_state = tmp_path / "private-state"
    assert private_state.is_dir()
    if os.name == "posix":
        assert private_state.stat().st_mode & 0o777 == 0o700


def test_pilot_preflight_rejects_demo_or_unscoped_data(tmp_path: Path):
    demo = _run_cli(tmp_path, str(APP / "demo-data" / "vault"))
    assert demo.returncode == 2
    assert "demo data cannot count" in demo.stderr

    unscoped = tmp_path / "unscoped"
    unscoped.mkdir()
    missing = _run_cli(tmp_path, str(unscoped))
    assert missing.returncode == 2
    assert "050 Daily Omi" in missing.stderr


def test_local_data_directory_can_be_isolated_outside_checkout(tmp_path: Path):
    private_state = tmp_path / "isolated-state"
    env = {**os.environ, "VITASIDE_LOCAL_DATA_DIR": str(private_state)}
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import user_context; print(user_context.DATA_DIR)",
        ],
        cwd=APP,
        env=env,
        text=True,
        capture_output=True,
        check=True,
    )
    assert result.stdout.strip() == str(private_state.resolve())


def test_sidecar_manifest_with_real_path_can_stay_outside_git(tmp_path: Path):
    vault = _vault(tmp_path)
    bundle_root = tmp_path / "private-state" / "sidecars"
    env = {
        **os.environ,
        "OMI_VAULT_PATH": str(vault),
        "VITASIDE_SIDECAR_DIR": str(bundle_root),
    }
    subprocess.run(
        [str(APP / "issue-sidecar.sh"), "sleep-stress-sidecar"],
        cwd=APP,
        env=env,
        text=True,
        capture_output=True,
        check=True,
    )
    manifest = bundle_root / "sleep-stress-sidecar" / "manifest.yaml"
    assert manifest.is_file()
    assert str(vault) in manifest.read_text(encoding="utf-8")
    assert REPO not in manifest.parents
    if os.name == "posix":
        assert bundle_root.stat().st_mode & 0o777 == 0o700
        assert manifest.parent.stat().st_mode & 0o777 == 0o700
        assert manifest.stat().st_mode & 0o777 == 0o600
