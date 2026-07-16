import { useState } from "react";
import { CalendarDays, Check, Circle, Download, Lock, ShieldCheck } from "lucide-react";

import type { PilotResponse } from "../api";


type Props = {
  state?: PilotResponse;
  demoMode?: boolean;
  busy?: boolean;
  error?: string;
  onEnroll: () => void | Promise<void>;
  onWithdraw: () => void | Promise<void>;
  onOpenSources: () => void;
};

export function PilotCard({ state, demoMode = false, busy = false, error, onEnroll, onWithdraw, onOpenSources }: Props) {
  const [consents, setConsents] = useState([false, false, false, false]);
  if (!state) return null;

  if (demoMode) {
    return (
      <section className="pilot-card demo-locked" aria-label="Private pilot preview">
        <div className="pilot-kicker"><ShieldCheck size={14} /> Private pilot</div>
        <h2>The pilot requires your own local data</h2>
        <p>This page is using sample data. It cannot join the pilot or count as personal evidence.</p>
        <button type="button" className="secondary pilot-primary" onClick={onOpenSources}>
          See local data setup
        </button>
        <p className="pilot-privacy">Preview only · no participant record is created.</p>
      </section>
    );
  }

  if (state.phase === "not_enrolled") {
    const labels = [
      "Use my health data only on this device",
      "This is my own real data — not demo or synthetic data",
      "Let me export only a de-identified completion summary",
      "Keep observations non-diagnostic and never change medication",
    ];
    const allConsented = consents.every(Boolean);
    return (
      <section className="pilot-card" aria-label="14-day local pilot">
        <div className="pilot-kicker"><ShieldCheck size={14} /> 14-day field pilot</div>
        <h2>Help test one useful observation</h2>
        <p>VitaSide does not ask for your name. Your health data and daily notes stay on this device.</p>
        <div className="pilot-consent">
          {labels.map((label, index) => (
            <label key={label}>
              <input
                type="checkbox"
                checked={consents[index]}
                onChange={(event) => setConsents((current) => current.map((value, item) => item === index ? event.target.checked : value))}
              />
              <span>{label}</span>
            </label>
          ))}
        </div>
        {error && <p className="action-loop-error" role="alert">{error}</p>}
        <button type="button" className="primary pilot-primary" disabled={busy || !allConsented} onClick={onEnroll}>
          <Lock size={14} /> {busy ? "Joining…" : "Join local pilot"}
        </button>
      </section>
    );
  }

  const steps = [
    ["Explicit consent", state.progress.consent],
    ["Real local data connected", state.progress.real_local_data],
    ["One observation selected", state.progress.observation_selected],
    ["Seven days elapsed", state.progress.seven_day_elapsed],
    [`At least 5 check-ins (${state.progress.checkins_recorded}/5)`, state.progress.checkins_recorded >= 5],
    ["Usefulness rated", state.progress.helpfulness_recorded],
  ] as const;

  return (
    <section className="pilot-card active" aria-label="14-day local pilot">
      <div className="pilot-kicker">
        <span><ShieldCheck size={14} /> Pilot progress</span>
        <span>{state.participant?.days_remaining ?? 0} days left</span>
      </div>
      <h2>{state.proof_ready ? "Your private proof is ready" : "Complete one 7-day observation"}</h2>
      <ul className="pilot-checklist">
        {steps.map(([label, done]) => (
          <li key={label} className={done ? "done" : ""}>
            {done ? <Check size={14} /> : <Circle size={14} />}{label}
          </li>
        ))}
      </ul>
      {!state.progress.real_local_data && state.phase !== "withdrawn" && (
        <button type="button" className="secondary pilot-primary" onClick={onOpenSources}>
          Connect real local data
        </button>
      )}
      {state.phase === "observing" && (
        <>
          <a className="secondary pilot-primary" href="/api/pilot/reminders.ics" download="vitaside-private-reminders.ics">
            <CalendarDays size={14} /> Add 7 private reminders
          </a>
          <p className="pilot-reminder-note">The calendar file contains generic dates only. Choose a local calendar if you do not want calendar sync.</p>
        </>
      )}
      {state.proof_ready && (
        <a className="primary pilot-primary" href="/api/pilot/evidence" download="vitaside-pilot-proof.json">
          <Download size={14} /> Export de-identified proof
        </a>
      )}
      {state.phase === "withdrawn" ? (
        <p className="pilot-withdrawn">Withdrawn. No completion proof can be exported.</p>
      ) : (
        <button type="button" className="pilot-withdraw" disabled={busy} onClick={onWithdraw}>
          Withdraw from pilot
        </button>
      )}
      {error && <p className="action-loop-error" role="alert">{error}</p>}
      <p className="pilot-privacy">No name, raw health data, excerpts, notes, or file paths are included in the proof.</p>
    </section>
  );
}
