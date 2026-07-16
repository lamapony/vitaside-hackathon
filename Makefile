# Repo-root shortcuts.
.PHONY: help install test pytest ci smoke demo serve-ui pilot pages mcp-config

help:
	@./scripts/vitaside help

install:
	@./scripts/vitaside install

test:
	@./scripts/vitaside test

pytest:
	@./scripts/vitaside pytest

ci:
	@./scripts/vitaside ci

smoke:
	@./scripts/vitaside smoke

demo:
	@./scripts/vitaside demo

serve-ui:
	@./scripts/vitaside serve-ui

pilot:
	@./scripts/vitaside pilot "$(OMI_VAULT_PATH)"

pages:
	@./scripts/vitaside pages

mcp-config:
	@./scripts/vitaside mcp-config
