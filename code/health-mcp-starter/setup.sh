#!/usr/bin/env bash
# VitaSide MVP setup — one command (uses project-local .venv)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

INSTALL_DEV=1
if [[ "${1:-}" == "--runtime-only" ]]; then
  INSTALL_DEV=0
elif [[ $# -gt 0 ]]; then
  echo "Usage: $0 [--runtime-only]" >&2
  exit 2
fi

echo "=== VitaSide MVP Setup ==="
if [[ ! -d .venv ]]; then
  echo "Creating .venv..."
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install -q -U pip
python -m pip install -q -r requirements.txt
if [[ "$INSTALL_DEV" -eq 1 ]]; then
  python -m pip install -q -r requirements-dev.txt
  if ! command -v npm >/dev/null 2>&1; then
    echo "npm is required for the development dashboard" >&2
    exit 1
  fi
  (cd ui && npm ci)
fi
python gen_demo_data.py 2>/dev/null || true
export OMI_VAULT_PATH="$ROOT/demo-data/vault"
export VITASIDE_DISABLE_CODEBASE_MEMORY="${VITASIDE_DISABLE_CODEBASE_MEMORY:-1}"
python seed_demo_manual_logs.py >/dev/null
chmod +x run-demo.sh run-demo-full.sh issue-sidecar.sh collaboration_demo.py serve-ui.sh install.sh
./issue-sidecar.sh sleep-stress-sidecar >/dev/null
./issue-sidecar.sh recovery-sidecar >/dev/null 2>&1 || true

echo ""
echo "Run MVP:     source .venv/bin/activate && ./run-demo.sh"
echo "Dashboard:   source .venv/bin/activate && ./serve-ui.sh"
echo "Unit tests:  source .venv/bin/activate && python -m pytest tests/ -q"
echo "Hardening:   ./run-demo-full.sh --hardening"
echo "MCP config:  ./install.sh  (prints VITASIDE_MANIFEST) or edit mcp-config.example.json"
echo "Release:     docs/RELEASE.md"
echo ""
python health-pattern-mcp.py --test && echo "Setup OK"
