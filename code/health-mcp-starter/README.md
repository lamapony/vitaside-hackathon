# Health Patterns MCP Server

> **Production-hardening active.** See [../../STATUS.md](../../STATUS.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [../../docs/AGENT-ONBOARDING.md](../../docs/AGENT-ONBOARDING.md).

MCP sidecar for Cursor, Hermes, or any stdio MCP host. Analyzes Omi notes + Apple Health (+ multi-source lanes) locally.

## Quick start

```bash
./install.sh
source .venv/bin/activate
python test_mvp.py # acceptance and API contract
make ci            # complete backend + UI production gate
./serve-ui.sh      # dashboard http://127.0.0.1:5173
```

Generate MCP config for Cursor/Hermes:

```bash
export OMI_VAULT_PATH="$HOME/Documents/Obsidian Vault"   # or keep demo-data/vault
./issue-sidecar.sh sleep-stress-sidecar
./write-mcp-config.sh sidecars/sleep-stress-sidecar/manifest.yaml mcp-config.local.json
```

## mcporter smoke (optional)

```bash
source .venv/bin/activate
npx mcporter list --stdio ".venv/bin/python health-pattern-mcp.py"
npx mcporter call --stdio ".venv/bin/python health-pattern-mcp.py" get_actionable_briefing --timeout 30000
npx mcporter call --stdio ".venv/bin/python health-pattern-mcp.py" analyze_lifestyle_patterns --timeout 30000
npx mcporter call --stdio ".venv/bin/python health-pattern-mcp.py" generate_doctor_report --timeout 30000
```

## Local Dashboard UI

```bash
./setup.sh          # creates .venv and installs requirements
./serve-ui.sh       # uses .venv/bin/python when present
```

Opens the local dashboard at `http://127.0.0.1:5173`: top insights with citations,
one evidence-gated seven-day observation with daily check-ins, manual profile/context,
timeline, condition packs (`migraine` / `bipolar`), and doctor handoff. API runs
locally on `http://127.0.0.1:8787`; raw Omi/Apple data is never sent to the network.

Manual context is stored locally in `local-data/user_context.json`:
- profile and current focus goal;
- conditions you want to track;
- medications and schedule;
- quick logs like “headache 7/10, took ibuprofen”.

The active observation and check-ins are stored separately in private
`local-data/action_loop.json`. VitaSide starts it only when an action has a dated,
readable citation and is not a clinical or medication change. It is an observational
prompt, never a diagnosis, prediction, or treatment recommendation.

The optional 14-day field-pilot card stores consent and a random participant ID in
the private state directory (`local-data/pilot.json` for the legacy/default launch).
It accepts only real local data, requires seven days
and at least five check-ins, records a 1–5 usefulness rating, and exports no raw
health text or paths. See [../../docs/PILOT-3-USERS.md](../../docs/PILOT-3-USERS.md).

For a real participant, use the repository-root launcher instead of the demo setup:

```bash
./scripts/vitaside pilot "/path/to/private/vault"
```

It rejects demo/repository-contained health data and keeps participant state,
audit log, and the path-bearing sidecar manifest in a private directory outside Git.

**Auto-fill:** the *My context* tab suggests meds/conditions/goals from Omi notes.
*Apply to empty fields* fills blanks only; manual edits are tagged `manual` and are not overwritten.

**Home:** the main tab shows *Focus this week* — concrete next steps.

`Generate bundle` also writes `out/vitaside-user-context-*.md` for your visit.

## Hermes (persistent)

Add to `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  health_patterns:
    command: /path/to/vitaside-hackathon/code/health-mcp-starter/.venv/bin/python
    args:
      - /path/to/vitaside-hackathon/code/health-mcp-starter/health-pattern-mcp.py
    env:
      VITASIDE_MANIFEST: /path/to/.../sidecars/sleep-stress-sidecar/manifest.yaml
      OMI_VAULT_PATH: /Users/YOUR_USERNAME/Documents/Obsidian Vault
    timeout: 180
```

Then restart Hermes — tools appear as `mcp_health_patterns_*`.

## Tools

### Omi
| Tool | Description |
|---|---|
| `analyze_lifestyle_patterns` | Parse Omi notes: sleep, stress, mood, symptoms |
| `find_correlation` | Date-aligned signal co-occurrence |
| `generate_doctor_report` | Doctor handoff report (Omi + Apple) |
| `list_data_sources` | What the server can see |
| `get_clinical_summary` | One-page clinical summary |
| `run_n1_compare` | N-of-1 exposure vs control days |
| `simulate_whatif` | Legacy-compatible name for an observational good-vs-poor sleep contrast; not a forecast |
| `export_fhir_bundle` | PGHD FHIR bundle (binned) |

### Apple Health
| Tool | Description |
|---|---|
| `load_apple_health_data` | Load export.xml or demo data |
| `analyze_apple_patterns` | HRV, sleep, steps, SpO2 trends |
| `combine_omi_and_apple` | Merge Omi + Apple by date |

## Apple Health export

1. iPhone: Settings → Privacy → Health → Export All Health Data
2. Copy `apple_health_export` to one of:
   - `~/Documents/Obsidian Vault/Apple Health/`
   - `~/Downloads/apple_health_export/`
   - `~/Desktop/apple_health_export/`
   - `~/Documents/apple_health_export/`

### Parsed from export.xml

**Quantitative (HKQuantityTypeIdentifier*):** heart rate, HRV, steps, sleep stages, SpO2, and more.

**Symptoms (HKCategoryTypeIdentifier*):** 40+ types including headache, fatigue, mood changes.

**Activity summaries:** Move / Exercise / Stand rings.

**Clinical records:** allergies, immunizations (metadata).

Parsing is scoped-path only — no network.

### No export.xml?

Demo mode returns ~30 days of representative sample data (HR ~72±8, sleep ~7±1.2h, steps 3k–15k).

## Roadmap

See `ROADMAP.md` for the full map.

## Architecture

```
health-pattern-mcp.py        application orchestration + MCP compatibility
├── analytics_depth.py       counts, uncertainty, Fisher tests, FDR
├── historical_contrasts.py  observational sleep comparisons (pure domain)
├── n1_compare.py            explicit within-person association
├── sidecar_protocol.py      scoped read, TTL, consent and audit adapter
├── api_server.py            local FastAPI delivery boundary
└── ui/                      React UI with Vitest component/data tests
```

`make architecture` rejects delivery/adapter imports from declared domain modules.

**Not a medical device.** Patterns for self-awareness and visit prep only.

## Multi-Source Data Collection

Supports data beyond Omi:
- Obsidian notes / codebase-memory indexed hits
- Hermes / agent conversations (proactive lane during device window)
- Wearables (Apple Health export.xml)
- **Doctor-prescribed physical device** (temporary collection window)
- **Frame glasses** (vision lifestyle capture via `frame/` + `~/vitaside/data/`)

See `multi_source_collector.py` for normalization to `HealthEvent` with citations.

Proactive mode: agent calls `monitor_device_window` during the doctor's device period.

## Frame Glasses Integration

Hardware capture lives in repo root `frame/` (BLE via frame-sdk). Events land in `~/vitaside/data/lifestyle_events.jsonl` or repo `data/` for demo. The dashboard shows a Frame panel via `/api/frame-glasses`.
