"""
Thin mcporter client for DeusData codebase-memory-mcp (Obsidian vault indexer).

Used by multi_source_collector.collect_obsidian_notes — read-only search_graph only.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


_CIRCUIT_OPEN_UNTIL = 0.0
_LAST_MCP_ERROR: Optional[Dict[str, Any]] = None


def _env_int(name: str, default: int, *, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        value = default
    return max(minimum, min(maximum, value))


def _record_failure(error: Dict[str, Any]) -> Dict[str, Any]:
    global _CIRCUIT_OPEN_UNTIL, _LAST_MCP_ERROR
    _LAST_MCP_ERROR = error
    cooldown_seconds = _env_int(
        "VITASIDE_CODEBASE_MEMORY_COOLDOWN_SECONDS",
        60,
        minimum=1,
        maximum=3600,
    )
    _CIRCUIT_OPEN_UNTIL = time.monotonic() + cooldown_seconds
    return error


def _record_success() -> None:
    global _CIRCUIT_OPEN_UNTIL, _LAST_MCP_ERROR
    _CIRCUIT_OPEN_UNTIL = 0.0
    _LAST_MCP_ERROR = None


def default_mcp_command() -> str:
    return os.getenv(
        "VITASIDE_CODEBASE_MEMORY_MCP",
        os.path.expanduser("~/.local/bin/codebase-memory-mcp"),
    )


def _mcporter_call(
    tool: str,
    args: Dict[str, Any],
    *,
    timeout_ms: Optional[int] = None,
) -> Dict[str, Any]:
    """Call the optional graph adapter without allowing it to break core flows."""
    if os.getenv("VITASIDE_DISABLE_CODEBASE_MEMORY", "").strip().lower() in ("1", "true", "yes"):
        return {"error": "codebase_memory_mcp_disabled"}
    if time.monotonic() < _CIRCUIT_OPEN_UNTIL:
        return {
            "error": "codebase_memory_mcp_circuit_open",
            "cause": (_LAST_MCP_ERROR or {}).get("error"),
        }

    timeout_ms = timeout_ms or _env_int(
        "VITASIDE_CODEBASE_MEMORY_TIMEOUT_MS",
        5000,
        minimum=250,
        maximum=60000,
    )
    cmd = default_mcp_command()
    if not Path(cmd).expanduser().exists():
        return _record_failure({"error": "codebase_memory_mcp_missing", "path": cmd})
    try:
        proc = subprocess.run(
            [
                "npx",
                "--yes",
                "mcporter",
                "call",
                "--stdio",
                cmd,
                tool,
                "--timeout",
                str(timeout_ms),
                "--args",
                json.dumps(args),
            ],
            capture_output=True,
            text=True,
            timeout=max(2.0, timeout_ms / 1000 + 2.0),
            cwd=str(Path(__file__).resolve().parent),
        )
    except subprocess.TimeoutExpired:
        return _record_failure(
            {
                "error": "codebase_memory_mcp_timeout",
                "tool": tool,
                "timeout_ms": timeout_ms,
            }
        )
    except OSError as exc:
        return _record_failure(
            {
                "error": "codebase_memory_mcp_unavailable",
                "tool": tool,
                "message": str(exc)[:300],
            }
        )
    if proc.returncode != 0:
        return _record_failure({
            "error": "mcporter_failed",
            "stderr": (proc.stderr or "")[-500:],
            "stdout": (proc.stdout or "")[-500:],
        })
    raw = (proc.stdout or "").strip()
    if not raw:
        return _record_failure({"error": "empty_response"})
    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        return _record_failure({"error": "invalid_json", "raw": raw[:500]})
    _record_success()
    return result


def list_indexed_projects() -> List[Dict[str, Any]]:
    out = _mcporter_call("list_projects", {})
    if out.get("error"):
        return []
    return list(out.get("projects") or [])


def resolve_project_for_vault(vault: Path) -> Optional[str]:
    explicit = os.getenv("VITASIDE_CODEBASE_MEMORY_PROJECT", "").strip()
    if explicit:
        return explicit
    vault_resolved = vault.expanduser().resolve()
    best: Optional[Tuple[int, str]] = None
    for proj in list_indexed_projects():
        root = proj.get("root_path")
        name = proj.get("name")
        if not root or not name:
            continue
        try:
            root_path = Path(root).resolve()
        except OSError:
            continue
        if vault_resolved == root_path or vault_resolved in root_path.parents or root_path in vault_resolved.parents:
            score = len(str(root_path))
            if best is None or score > best[0]:
                best = (score, str(name))
    return best[1] if best else None


def _is_note_hit(row: Dict[str, Any]) -> bool:
    label = str(row.get("label") or "")
    if label in ("Folder", "Module"):
        return False
    fp = str(row.get("file_path") or row.get("name") or "")
    return fp.endswith(".md") or label in ("File", "Document", "Markdown")


def search_vault_graph(
    project: str,
    query: str,
    *,
    limit: int = 8,
    file_pattern: Optional[str] = None,
) -> List[Dict[str, Any]]:
    args: Dict[str, Any] = {"project": project, "query": query, "limit": limit}
    if file_pattern:
        args["file_pattern"] = file_pattern
    out = _mcporter_call("search_graph", args)
    if out.get("error"):
        return []
    hits = [r for r in (out.get("results") or []) if _is_note_hit(r)]
    return hits


DEFAULT_HEALTH_QUERIES = ("sleep", "stress", "headache", "сон", "стресс", "health", "mood")


def search_health_note_hits(
    vault: Path,
    *,
    queries: Optional[List[str]] = None,
    max_hits: int = 12,
) -> Dict[str, Any]:
    project = resolve_project_for_vault(vault)
    if not project:
        unavailable = _LAST_MCP_ERROR is not None
        return {
            "backend": "codebase_memory_mcp",
            "status": "unavailable" if unavailable else "no_project",
            "hits": [],
            "project": None,
            **({"error": dict(_LAST_MCP_ERROR or {})} if unavailable else {}),
        }
    seen: set[str] = set()
    hits: List[Dict[str, Any]] = []
    for q in queries or list(DEFAULT_HEALTH_QUERIES):
        for row in search_vault_graph(project, q, limit=6, file_pattern="**/*.md"):
            key = str(row.get("qualified_name") or row.get("file_path") or row.get("name"))
            if key in seen:
                continue
            seen.add(key)
            hits.append({**row, "matched_query": q})
            if len(hits) >= max_hits:
                break
        if len(hits) >= max_hits:
            break
    return {
        "backend": "codebase_memory_mcp",
        "status": "ok" if hits else ("unavailable" if _LAST_MCP_ERROR else "empty"),
        "project": project,
        "hits": hits,
        **({"error": dict(_LAST_MCP_ERROR or {})} if not hits and _LAST_MCP_ERROR else {}),
    }
