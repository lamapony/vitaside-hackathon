# VitaSide offline CI (VIT-45) — no real vault paths; demo-data only.
ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
export OMI_VAULT_PATH ?= $(ROOT)/demo-data/vault
export VITASIDE_MANIFEST ?= $(ROOT)/sidecars/sleep-stress-sidecar/manifest.yaml
PYTHON ?= python3

.PHONY: ci deps ui-deps issue-sidecars pytest architecture ui-test ui-build smoke mcporter expired mcp-selftest

ci: deps ui-deps issue-sidecars architecture pytest ui-test ui-build mcp-selftest smoke
	@echo "=== make ci OK ==="

deps:
	$(PYTHON) -m pip install -q -U pip
	$(PYTHON) -m pip install -q -r requirements.txt -r requirements-dev.txt

ui-deps:
	npm --prefix ui ci

issue-sidecars:
	OMI_VAULT_PATH="$(ROOT)/demo-data/vault" ./issue-sidecar.sh sleep-stress-sidecar >/dev/null

pytest:
	VITASIDE_DISABLE_CODEBASE_MEMORY=1 $(PYTHON) -m coverage erase
	VITASIDE_DISABLE_CODEBASE_MEMORY=1 $(PYTHON) -m coverage run --source=. -m pytest tests/ -q
	VITASIDE_DISABLE_CODEBASE_MEMORY=1 $(PYTHON) -m coverage run --append --source=. test_mvp.py
	$(PYTHON) -m coverage report \
		--omit='tests/*,test_mvp.py,azure_share_server.py,collaboration_demo.py,demo_briefing.py,gen_demo_data.py,run_demo_check.py,seed_demo_manual_logs.py' \
		--fail-under=75

architecture:
	$(PYTHON) scripts/check_architecture.py

ui-test:
	npm --prefix ui test

ui-build:
	npm --prefix ui run build

smoke:
	./serve-ui.sh --smoke

mcporter:
	bash test-mcporter.sh

expired:
	bash test-mcporter-expired.sh

mcp-selftest:
	$(PYTHON) health-pattern-mcp.py --test
