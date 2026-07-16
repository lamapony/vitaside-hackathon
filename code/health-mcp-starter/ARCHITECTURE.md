# VitaSide production architecture

VitaSide follows dependency inversion even while the original flat modules are being
incrementally packaged. CI enforces the boundary that matters most: analytical/domain
code must never import delivery frameworks, persistence orchestration, MCP, or cloud
adapters.

## Layers

1. **Domain and evidence** — `analytics_depth.py`, `n1_compare.py`,
   `smart_analytics.py`, `omi_parser_quality.py`, condition/FHIR/skin calculations.
   These modules accept values and return values. They do not know FastAPI, MCP,
   manifests, environment paths, or Azure.
2. **Application orchestration** — the use cases currently exposed through
   `health-pattern-mcp.py`: analyze, compare, prepare a visit packet, and export.
   This layer coordinates domain functions and ports.
3. **Ports and adapters** — filesystem/vault collection, codebase-memory,
   sidecar manifests, private user/action-loop storage, SQLite, Frame/Apple/Omi readers,
   and optional Azure transport.
   Optional adapters must time out, open a circuit, and fall back without breaking a
   local use case.
4. **Delivery** — `api_server.py`, FastMCP tool registration, CLI scripts, and React.
   Delivery maps validated requests to application use cases and owns HTTP/MCP error
   semantics; it must not contain statistical calculations.

## Invariants

- Domain modules have no delivery or adapter imports. Run
  `python scripts/check_architecture.py`.
- Every outward payload is built through `azure_contract.build_payload` and validated
  immediately before transport.
- Every result that resembles a causal or clinical claim carries evidence grade,
  uncertainty, limitations, and `causal_interpretation: false` unless a future,
  separately reviewed causal design supports otherwise.
- Optional services cannot be required for tests, local analysis, or visit exports.
- The public API/MCP response shapes remain compatibility boundaries during module
  extraction; compatibility aliases must be labelled as legacy where semantics change.

## Migration sequence

The remaining large orchestration file will be reduced use case by use case. New
business logic belongs in domain/application modules; only registration and backwards
compatible wrappers stay in `health-pattern-mcp.py`. Each extraction must add a
contract test before removing the old implementation.
