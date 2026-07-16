# VitaSide — Project Status

**Last updated:** 2026-07-15
**Status:** Production baseline passed for the defined local-first scope (8.3/10)

VitaSide is a local-first health-pattern and doctor-visit preparation product. It is not a medical device and does not diagnose, prescribe, or claim causality.

## Current production gates

Run from the repository root:

```bash
make install       # fresh local environment, locked UI dependencies, demo fixture
make ci            # architecture + Python + acceptance + UI tests/build
make serve-ui      # API and dashboard smokeable on localhost
```

The active workflow is `.github/workflows/ci.yml`. It runs on pushes to `main` and `vitaside/**`, and on pull requests.

Current locally and clean-install verified baseline:

- Python unit/integration suite: 101 tests;
- acceptance and OpenAPI contract suite: green;
- frontend: 21 Vitest scenarios plus TypeScript/Vite production build;
- full UI/API smoke: seven live routes through the Vite proxy;
- application-module coverage gate: at least 75%;
- architecture dependency check: eight pure domain/statistical modules;
- optional codebase-memory integration disabled in deterministic CI and protected by timeout/circuit breaker at runtime.

Counts are intentionally not embedded in CLI help because they change as coverage grows. CI is the source of truth.

The evidence-weighted review, release scope, and remaining P2 work are recorded in
[`PRODUCTION_READINESS.md`](PRODUCTION_READINESS.md). The score does not apply to a
medical-device, diagnostic, regulated-clinical, public-network, or multi-tenant deployment.

## Architecture

| Boundary | Main modules | Rule |
|---|---|---|
| Domain/evidence | `analytics_depth.py`, `historical_contrasts.py`, `n1_compare.py`, `condition_tracking.py`, `fhir_export.py` | No FastAPI, MCP, cloud, sidecar, or storage-adapter imports |
| Application | `health-pattern-mcp.py` | Orchestrates use cases and preserves public MCP compatibility |
| Adapters | `sidecar_protocol.py`, `multi_source_collector.py`, `codebase_memory_client.py`, `azure_*`, `user_context.py` | Fail closed for scope/consent; optional services fail soft |
| Delivery | `api_server.py`, `ui/` | Local-host boundary, CSRF/host checks, bounded streaming uploads, safe errors |

See [`code/health-mcp-starter/ARCHITECTURE.md`](code/health-mcp-starter/ARCHITECTURE.md) for dependency invariants and the incremental decomposition path.

## Evidence semantics

- Temporal associations use actual exposure/control counts, Fisher exact tests, uncertainty intervals, and Benjamini-Hochberg false-discovery-rate adjustment.
- The public MCP name `simulate_whatif` remains for compatibility, but schema `2.0` returns `historical_contrasts`; `projected_outcomes` is explicitly a legacy alias.
- Historical comparisons require both comparison groups and actual next-calendar-day observations. Missing dated days remain valid zero-signal controls.
- N-of-1 output is labelled observational and non-causal.
- Reports show absolute percentage-point differences, 95% intervals, and evidence grade instead of forecast language.
- The seven-day action loop starts only from a dated, readable personal excerpt, rejects low-confidence or clinical/medication actions, and remains explicitly observational.
- The 14-day field-pilot protocol records explicit local consent, requires real (not demo) data, captures a 1–5 usefulness rating, and exports only a de-identified completion proof. The three-user outcome is still pending real participant completion; fixtures do not count.

## Security and privacy controls

- Local FastAPI accepts trusted localhost hosts/origins and blocks cross-origin browser mutations.
- Report paths use resolved containment checks; uploads are streamed with a configurable hard limit.
- Health/readiness endpoints do not reveal filesystem paths. Requests and failures receive correlation IDs; raw exception text is hidden by default.
- Outbound Azure payloads require consent, are minimized, and reject raw Markdown/file paths.
- User context is local, size-bounded, atomically replaced, and stored with private filesystem permissions where supported.
- Action-loop check-ins use the same atomic private local boundary, expose no storage path, and have no cloud sync.
- The real-participant launcher rejects demo or repository-contained health data and keeps pilot state, audit logs, and path-bearing manifests in a private external directory. Optional calendar reminders contain generic dates only.
- Sidecar access remains manifest-scoped, TTL-bound, revocable, and audited.

## What shipped

| Component | Location | Notes |
|---|---|---|
| MCP application | `code/health-mcp-starter/health-pattern-mcp.py` | Omi, Apple Health, FHIR, conditions, visit packets |
| Local API | `code/health-mcp-starter/api_server.py` | FastAPI, health/readiness, safe error/request telemetry |
| React dashboard | `code/health-mcp-starter/ui/` | Local API or explicit demo transport |
| Sidecar protocol | `code/health-mcp-starter/sidecar_protocol.py` | Manifest, TTL, scopes, audit, device window |
| Multi-source collector | `code/health-mcp-starter/multi_source_collector.py` | Optional sources with provenance and fallbacks |
| Longitudinal store | `code/health-mcp-starter/longitudinal_store.py` | Scoped SQLite, idempotent versioned schema migration |
| Evidence-to-action loop | `code/health-mcp-starter/action_loop.py`, `ui/src/components/ActionLoopCard.tsx` | Evidence-gated seven-day observation with daily local check-ins |
| Field-pilot proof | `code/health-mcp-starter/pilot_protocol.py`, `scripts/verify_pilot.py`, `docs/PILOT-3-USERS.md` | Local consent/progress and de-identified three-participant acceptance gate |
| Static demo | `docs/` | GitHub Pages sample-data build |

## Remaining limitations

- Azure live enhancement/share still requires explicit credentials and consent; the default product path is local.
- Google Health remains a catalog/demo fallback rather than a production parser.
- Frame MCP hardware integration is not covered by the core offline CI; the repository contains the BLE capture path and local API surface.
- The MCP application file is still a compatibility facade with substantial orchestration. New domain logic must be extracted rather than added there.
- This is decision-support/visit-prep software, not clinically validated software. Any medical-device or regulated deployment needs a separate quality-management, risk, validation, and regulatory program.

## Agent onboarding

Use [`docs/AGENT-ONBOARDING.md`](docs/AGENT-ONBOARDING.md). Never commit real vault paths or health data; configure `OMI_VAULT_PATH` and issue a scoped sidecar manifest locally.

## License

MIT — see [`LICENSE`](LICENSE).
