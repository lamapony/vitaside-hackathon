# VitaSide: 3-user local field pilot

## Sprint outcome

Within 14 days, three distinct people use their own local health data to select
and finish one safe seven-day observation in VitaSide. At least two rate the
experience 4 or 5 out of 5 for helping them decide what to do next.

This is a product-usefulness pilot, not clinical validation. It must not collect
diagnoses, test treatment efficacy, or ask anyone to change medication or care.

## What counts

Each participant must produce one `vitaside-pilot-proof.json` for which:

- the participant explicitly attested that the source contains their own real data, not demo or synthetic data;
- a real local Omi source was connected; Apple Health can enrich the observation but the current pilot launcher still requires a dated Omi note for its evidence gate;
- the observation began from a dated personal excerpt accepted by the evidence gate;
- at least seven calendar days elapsed before review;
- at least five daily check-ins were recorded;
- the observation was reviewed and usefulness was rated from 1 to 5;
- completion happened within the participant's 14-day window;
- no cloud transfer, diagnosis, causal claim, medication change, raw health data, excerpt, note, or local path appears in the proof.

Demo/sample data never qualifies. Closing early never qualifies. A rating below
4 still counts as a completed participant, but the sprint succeeds only if at
least two of three ratings are 4 or 5.

## Recruit exactly three participants

Suggested invitation:

> We are testing whether VitaSide can turn your existing local health notes or
> wearable export into one useful, non-medical seven-day observation. Your raw
> data stays on your computer. The app does not ask for your name and exports
> only a small completion proof with a random ID and a 1–5 usefulness rating.
> It does not diagnose or recommend changing medication or care. Setup takes
> about 20 minutes, followed by a daily check-in under one minute for seven days.

The coordinator must personally confirm the proofs came from three distinct
volunteers. Do not put participant names, contact details, health information,
proof files, or local paths in the repository. Do not ask participants to share
screenshots or raw data.

## Participant runbook

### Day 0: local setup and consent

1. Install and start VitaSide:

   ```bash
   git clone https://github.com/lamapony/vitaside-hackathon.git
   cd vitaside-hackathon
   ./scripts/vitaside pilot "$HOME/path/to/your/real/local/vault"
   ```

   To validate the vault without installing or starting anything:

   ```bash
   ./scripts/vitaside pilot --check-only "$HOME/path/to/your/real/local/vault"
   ```

   To run a non-interactive local API/UI smoke before onboarding:

   ```bash
   ./scripts/vitaside pilot --smoke "$HOME/path/to/your/real/local/vault"
   ```

   The launcher rejects the bundled demo vault, any health-data directory inside
   the Git checkout, a missing `050 Daily Omi` scope, and an empty note scope. It
   stores pilot state, audit log, and the sidecar manifest under
   `~/.local/share/vitaside-pilot` by default, outside the repository. Override
   that location with `VITASIDE_LOCAL_DATA_DIR` if needed, but keep it outside Git.

2. Open `http://127.0.0.1:5173`. Confirm the top strip says **Live API connected**, not sample data.
3. In **Data sources**, confirm at least one supported real source is connected. An Omi vault must contain at least one scoped, parseable note; a demo vault does not count.
4. On the dashboard, read and select all four pilot statements, including the explicit confirmation that the source is your own real data rather than demo or synthetic data. The app generates a random participant ID locally; it does not collect a name or email.
5. Review the proposed action and its dated evidence. Start only if it is small, reversible, and comfortable. Do not proceed if it asks for a diagnosis, treatment, medication change, or change in clinical care.

### Days 1–7: one observation

- Record **Done today** or **Not today** once a day. Both are valid observations; honesty matters more than adherence.
- Record at least five days. Daily notes are optional and stay local.
- After starting, select **Add 7 private reminders** if useful. The downloaded calendar contains only seven generic check-in dates and one review date—no action, health text, participant ID, or path. Import it into a local calendar if you do not want calendar sync.
- Do not use the pilot to delay or replace professional care.

### Day 8: review and export

1. Once **Review due** appears, rate whether the observation helped you decide what to do next from 1 to 5.
2. Finish the observation. The pilot checklist must show all requirements complete.
3. Select **Export de-identified proof**.
4. Open the JSON before sharing. It should contain a random participant ID, dates, counts, source identifiers, safety/privacy booleans, and the usefulness rating—never health text or file paths.
5. Send only `vitaside-pilot-proof.json` to the coordinator.

Days 9–14 are buffer for setup support or missed starts. A proof does not qualify
if its observation closes after the participant's `ends_on` date.

## Coordinator verification

Put the three received proof files in a private folder outside the repository,
then run:

```bash
cd code/health-mcp-starter
python3 scripts/verify_pilot.py \
  /private/pilot/proof-1.json \
  /private/pilot/proof-2.json \
  /private/pilot/proof-3.json
```

The sprint succeeds only when the command returns exit code `0` and prints:

```json
{
  "success": true,
  "participants_completed": 3,
  "participants_helpful": 2,
  "target": {
    "participants": 3,
    "minimum_helpful": 2
  },
  "errors": []
}
```

`participants_helpful` may be 3. Preserve the aggregate result, not the three
proof files, in project documentation. If any participant reports a diagnostic,
medication, privacy, or safety issue, record the product issue without health
details and treat the safety criterion as failed until it is resolved.

Before accepting a proof, confirm out of band that it came from the volunteer
assigned to that slot. The JSON proves the product gates and carries the
participant's real-data attestation; it does not cryptographically prove a
human identity. Never add the identity-to-slot mapping to this repository.

## Sprint decision

- **Pass:** three distinct completed proofs, at least two ratings of 4–5, zero privacy/safety violations.
- **Learn/iterate:** three complete but fewer than two ratings of 4–5. Review friction and usefulness feedback without changing the evidence or safety gates.
- **Fail safely:** fewer than three complete proofs, any demo/early proof, or any privacy/safety violation. Do not reinterpret incomplete data as success.
