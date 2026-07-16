# VitaSide production-readiness review

**Reviewed:** 2026-07-15

**Score:** **8.3/10**

**Scope:** local-first, single-user health-pattern and doctor-visit preparation
software. This score does not cover medical-device, diagnostic, regulated clinical,
or public multi-tenant deployment.

## Scorecard

| Area | Weight | Score | Evidence |
|---|---:|---:|---|
| Architecture and maintainability | 20% | 8.2 | Domain/evidence boundary, automated import rule for eight modules, presentation-only React shell, compatibility facade kept at the edge |
| Reliability and reproducibility | 15% | 8.6 | Clean `make install && make ci`, deterministic fixture, atomic local writes, readiness checks, fail-soft optional integrations |
| Automated verification | 20% | 8.4 | 101 Python tests, acceptance/OpenAPI contract suite, 21 UI tests, TypeScript/Vite build, API/UI smoke, 80% application coverage |
| Security and privacy | 15% | 8.2 | Loopback host/origin boundary, mutation CSRF guard, path containment, bounded streamed uploads, private atomic context/action files, consent and outbound minimization |
| Evidence and statistical integrity | 15% | 8.6 | Actual exposure/control counts, Wilson intervals, Fisher exact tests, Benjamini-Hochberg FDR, minimum support, evidence-gated action loop, non-causal language |
| Operations and observability | 7.5% | 7.8 | Safe health/readiness endpoints, request/error IDs, structured completion logs, version/build metadata |
| Developer experience and docs | 7.5% | 8.5 | One-command bootstrap/gate, locked direct dependencies and UI lockfile, active CI, architecture/status documentation |

Weighted score: **8.3/10** (rounded from 8.35).

## Verification record

The following gates passed on a clean repository copy without an inherited virtual
environment, `node_modules`, build output, or VitaSide environment variables:

```bash
make install
make ci
```

The 2026-07-15 run produced:

- architecture boundaries: 8 domain modules checked;
- Python unit/integration: 101 passed;
- MVP and API/OpenAPI acceptance: all checks passed;
- application coverage: 80%, required minimum 75%;
- UI: 9 files / 21 tests passed;
- TypeScript and Vite production build: passed;
- local API/UI smoke and MCP self-test: passed;
- npm audit during clean install: 0 known vulnerabilities.

## Release decision

**Pass for the defined local-first product scope.** No open P0 or P1 issue was found
in this review. The product can be developed and released as non-diagnostic,
single-user visit-preparation software, provided the CI gate remains required.

## Remaining P2 work

- Complete the documented three-user, 14-day field pilot. The privacy-safe proof and verifier are implemented, but real-user usefulness evidence is intentionally not replaced by test fixtures.
- Continue shrinking `health-pattern-mcp.py` and `api_server.py`; new domain logic
  must not be added to either compatibility/delivery facade.
- Add real-browser end-to-end coverage and hardware-in-the-loop tests for Frame/Omi
  connectors when those paths become release-critical.
- Add metrics/tracing export and operator alerting if the product grows beyond a
  single local process.
- Run automated Python dependency vulnerability scanning in CI in addition to the
  locked dependency install and npm audit.
- Treat any public-network, multi-user, diagnostic, or regulated deployment as a new
  threat model and readiness review; it requires authentication/authorization,
  tenancy controls, formal clinical validation, and a regulatory quality program.

## Non-negotiable release gates

- `make ci` stays green on the release commit.
- No real health data, vault path, credential, or consent record enters the repository.
- Statistical output remains observational and exposes support, uncertainty, and
  limitations.
- Optional cloud, graph, and hardware adapters cannot break the default local flow.
- A change crossing a dependency boundary must update the architecture check before
  it is merged.
