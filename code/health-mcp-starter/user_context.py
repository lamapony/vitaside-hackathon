"""Local user-entered context for the VitaSide dashboard.

This is intentionally simple JSON storage. It lets the UI capture important
manual context without sending anything to a cloud service or modifying Omi notes.
"""
from __future__ import annotations

import datetime
import json
import os
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, List


ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(
    os.getenv("VITASIDE_LOCAL_DATA_DIR", str(ROOT / "local-data"))
).expanduser().resolve()
CONTEXT_PATH = DATA_DIR / "user_context.json"
MAX_CONTEXT_BYTES = 1024 * 1024


DEFAULT_CONTEXT: Dict[str, Any] = {
    "profile": {
        "display_name": "",
        "age": "",
        "timezone": "",
        "main_goal": "",
        "doctor_notes": "",
    },
    "conditions": [],
    "medications": [],
    "goals": [],
    "manual_logs": [],
    "updated_at": None,
}


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _merge_defaults(data: Dict[str, Any]) -> Dict[str, Any]:
    merged = json.loads(json.dumps(DEFAULT_CONTEXT))
    for key, value in data.items():
        merged[key] = value
    for key, value in DEFAULT_CONTEXT["profile"].items():
        merged.setdefault("profile", {})
        merged["profile"].setdefault(key, value)
    return merged


def _atomic_write_text(path: Path, text: str) -> None:
    """Durably replace a private local file without exposing partial writes."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        path.parent.chmod(0o700)
    except OSError:
        pass
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent, text=True)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        temporary_path.chmod(0o600)
        os.replace(temporary_path, path)
        path.chmod(0o600)
    finally:
        temporary_path.unlink(missing_ok=True)


def load_context() -> Dict[str, Any]:
    if not CONTEXT_PATH.exists():
        return _merge_defaults({})
    try:
        return _merge_defaults(json.loads(CONTEXT_PATH.read_text(encoding="utf-8")))
    except json.JSONDecodeError:
        backup = CONTEXT_PATH.with_suffix(".broken.json")
        CONTEXT_PATH.replace(backup)
        return _merge_defaults({"storage_recovery": "invalid_json_quarantined"})


def save_context(data: Dict[str, Any]) -> Dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    context = _merge_defaults(data)
    context["updated_at"] = _now()
    serialized = json.dumps(context, ensure_ascii=False, indent=2)
    if len(serialized.encode("utf-8")) > MAX_CONTEXT_BYTES:
        raise ValueError(f"User context exceeds {MAX_CONTEXT_BYTES} bytes")
    _atomic_write_text(CONTEXT_PATH, serialized)
    return context


def update_profile(profile: Dict[str, Any]) -> Dict[str, Any]:
    context = load_context()
    merged = {**context.get("profile", {}), **profile}
    merged["source"] = "manual"
    context["profile"] = merged
    return save_context(context)


def replace_list(kind: str, items: List[Dict[str, Any]]) -> Dict[str, Any]:
    if kind not in {"conditions", "medications", "goals"}:
        raise ValueError(f"Unsupported context list: {kind}")
    if len(items) > 200:
        raise ValueError(f"Too many {kind}; maximum is 200")
    context = load_context()
    normalized = []
    for item in items:
        row = _normalize_item(item)
        row["source"] = "manual"
        normalized.append(row)
    context[kind] = normalized
    return save_context(context)


def add_manual_log(log: Dict[str, Any]) -> Dict[str, Any]:
    context = load_context()
    item = _normalize_item(log)
    item.setdefault("id", uuid.uuid4().hex[:12])
    item.setdefault("date", datetime.date.today().isoformat())
    item.setdefault("type", "note")
    item["source"] = "manual"
    context.setdefault("manual_logs", [])
    context["manual_logs"].insert(0, item)
    context["manual_logs"] = context["manual_logs"][:200]
    return save_context(context)


def delete_manual_log(log_id: str) -> Dict[str, Any]:
    context = load_context()
    context["manual_logs"] = [log for log in context.get("manual_logs", []) if log.get("id") != log_id]
    return save_context(context)


def _normalize_item(item: Dict[str, Any]) -> Dict[str, Any]:
    clean = {str(k): v for k, v in item.items() if v not in (None, "")}
    clean.setdefault("id", uuid.uuid4().hex[:12])
    return clean


def summarize_context(context: Dict[str, Any] | None = None) -> Dict[str, Any]:
    context = context or load_context()
    profile = context.get("profile", {})
    recent_logs = context.get("manual_logs", [])[:5]
    return {
        "display_name": profile.get("display_name", ""),
        "main_goal": profile.get("main_goal", ""),
        "conditions_count": len(context.get("conditions", [])),
        "medications_count": len(context.get("medications", [])),
        "goals_count": len(context.get("goals", [])),
        "manual_logs_count": len(context.get("manual_logs", [])),
        "recent_logs": recent_logs,
        "updated_at": context.get("updated_at"),
    }


def write_context_note(context: Dict[str, Any] | None = None) -> Path:
    context = context or load_context()
    out = ROOT / "out"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"vitaside-user-context-{datetime.date.today().isoformat()}.md"
    profile = context.get("profile", {})
    lines = [
        "# VitaSide User Context",
        "",
        "Manual context entered locally in the VitaSide dashboard.",
        "",
        "## Profile",
        f"- Name: {profile.get('display_name', '')}",
        f"- Age: {profile.get('age', '')}",
        f"- Main goal: {profile.get('main_goal', '')}",
        f"- Doctor notes: {profile.get('doctor_notes', '')}",
        "",
        "## Conditions",
    ]
    lines.extend(_markdown_items(context.get("conditions", []), ["name", "status", "notes"]))
    lines += ["", "## Medications"]
    lines.extend(_markdown_items(context.get("medications", []), ["name", "dose", "schedule", "notes"]))
    lines += ["", "## Goals"]
    lines.extend(_markdown_items(context.get("goals", []), ["title", "target", "notes"]))
    lines += ["", "## Recent manual logs"]
    lines.extend(_markdown_items(context.get("manual_logs", [])[:20], ["date", "type", "text", "severity"]))
    _atomic_write_text(path, "\n".join(lines) + "\n")
    return path


def _markdown_items(items: List[Dict[str, Any]], keys: List[str]) -> List[str]:
    if not items:
        return ["- None yet"]
    rows = []
    for item in items:
        parts = [str(item.get(key, "")).strip() for key in keys if item.get(key)]
        rows.append(f"- {' · '.join(parts)}")
    return rows
