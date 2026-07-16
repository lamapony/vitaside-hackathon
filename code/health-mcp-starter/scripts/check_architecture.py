#!/usr/bin/env python3
"""Fail CI when dependency direction leaks into domain/statistical modules."""
from __future__ import annotations

import ast
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DOMAIN_MODULES = {
    "analytics_depth.py",
    "condition_tracking.py",
    "fhir_export.py",
    "historical_contrasts.py",
    "n1_compare.py",
    "omi_parser_quality.py",
    "skin_analysis.py",
    "smart_analytics.py",
}
FORBIDDEN_DOMAIN_IMPORTS = {
    "api_server",
    "azure_boost",
    "codebase_memory_client",
    "multi_source_collector",
    "sidecar_protocol",
    "user_context",
    "mcp",
    "fastapi",
}


def imported_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".", 1)[0])
    return roots


def main() -> int:
    violations: list[str] = []
    for filename in sorted(DOMAIN_MODULES):
        path = ROOT / filename
        if not path.exists():
            violations.append(f"missing declared domain module: {filename}")
            continue
        forbidden = sorted(imported_roots(path) & FORBIDDEN_DOMAIN_IMPORTS)
        if forbidden:
            violations.append(f"{filename} imports delivery/adapter modules: {', '.join(forbidden)}")

    if violations:
        print("Architecture boundary violations:")
        for violation in violations:
            print(f"- {violation}")
        return 1
    print(f"Architecture boundaries OK ({len(DOMAIN_MODULES)} domain modules checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
