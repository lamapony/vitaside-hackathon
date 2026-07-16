import { ActionLoopResponse, Briefing, NextStep, PilotResponse, Sidecar, TimelineEntry, UserContext } from "../api";
import { ActionLoopCard } from "../components/ActionLoopCard";
import { PilotCard } from "../components/PilotCard";
import { NextStepsPanel } from "../components/NextStepsPanel";
import { WelcomeHero } from "../components/WelcomeHero";
import { DemoGuide } from "../components/DemoGuide";
import { ConnectedSources } from "../components/ConnectedSources";
import { FrameGlasses } from "../components/FrameGlasses";
import { SignalTrendChart } from "../components/SignalTrendChart";
import type { TabId } from "../components/Sidebar";
import { Activity, ArrowRight, ChevronDown, ShieldCheck, User } from "lucide-react";

type Props = {
  briefing?: Briefing;
  sidecar?: Sidecar;
  demoMode?: boolean;
  context?: UserContext;
  nextSteps: NextStep[];
  actionLoop?: ActionLoopResponse;
  actionLoopBusy?: boolean;
  actionLoopError?: string;
  onStartAction: () => void | Promise<void>;
  onCheckInAction: (status: "done" | "not_today") => void | Promise<void>;
  onCloseAction: (helpfulnessRating: number) => void | Promise<void>;
  pilot?: PilotResponse;
  pilotBusy?: boolean;
  pilotError?: string;
  onEnrollPilot: () => void | Promise<void>;
  onWithdrawPilot: () => void | Promise<void>;
  timelineEntries?: TimelineEntry[];
  pendingSuggestions: number;
  onNavigate: (tab: TabId) => void;
};

function profileCompleteness(context?: UserContext) {
  const items = [
    { label: "Profile", done: !!(context?.profile?.display_name) },
    { label: "Goal", done: !!(context?.profile?.main_goal) },
    { label: "Conditions", done: (context?.conditions?.length ?? 0) > 0 },
    { label: "Medications", done: (context?.medications?.length ?? 0) > 0 },
    { label: "Logs", done: (context?.manual_logs?.length ?? 0) > 0 },
  ];
  return { items, filled: items.filter((i) => i.done).length, total: items.length };
}

export function Dashboard({
  briefing,
  sidecar,
  demoMode = false,
  context,
  nextSteps,
  actionLoop,
  actionLoopBusy,
  actionLoopError,
  onStartAction,
  onCheckInAction,
  onCloseAction,
  pilot,
  pilotBusy,
  pilotError,
  onEnrollPilot,
  onWithdrawPilot,
  timelineEntries = [],
  pendingSuggestions,
  onNavigate,
}: Props) {
  const insights = briefing?.top_insights ?? [];
  const secondary = insights.slice(1, 3);
  const profile = context?.profile;
  const completeness = profileCompleteness(context);
  const isNewUser = !profile?.display_name && pendingSuggestions > 0;

  return (
    <section className="dashboard-page fade-in">
      <DemoGuide onNavigate={onNavigate} />
      <WelcomeHero
        briefing={briefing}
        sidecar={sidecar}
        displayName={profile?.display_name}
      />

      <ActionLoopCard
        state={actionLoop}
        busy={actionLoopBusy}
        error={actionLoopError}
        onStart={onStartAction}
        onCheckIn={onCheckInAction}
        onClose={onCloseAction}
        onOpenSources={() => onNavigate("datasources")}
      />

      {isNewUser && (
        <div className="onboarding-banner">
          <div>
            <strong>Complete your health profile</strong>
            <p>
              We found {pendingSuggestions} suggestions from your notes — confirm your profile and context
              so visit questions and trends reflect your situation.
            </p>
          </div>
          <button type="button" className="primary" onClick={() => onNavigate("context")}>
            Fill in context <ArrowRight size={16} />
          </button>
        </div>
      )}

      <div className="dashboard-workspace" aria-label="Supporting evidence and optional next steps">
        <div className="dashboard-evidence">
          {timelineEntries.length > 0 && (
            <section className="trend-section">
              <div className="section-heading-row">
                <div>
                  <p className="eyebrow">Recent movement</p>
                  <h2>Your timeline at a glance</h2>
                </div>
                <Activity size={18} />
              </div>
              <SignalTrendChart entries={timelineEntries} activeSignal="all" />
            </section>
          )}

          {secondary.length > 0 && (
            <section className="observation-section">
              <div className="section-heading-row">
                <div>
                  <p className="eyebrow">Also observed</p>
                  <h2>Supporting patterns</h2>
                </div>
                <button type="button" className="action-link" onClick={() => onNavigate("smart")}>
                  Open analysis <ArrowRight size={14} />
                </button>
              </div>
              <div className="observation-list">
                {secondary.map((ins) => (
                  <div key={ins.headline} className="observation-row">
                    <span className="observation-dot" />
                    <div>
                      <strong>{ins.headline}</strong>
                      <p>{ins.detail}</p>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}

        </div>

        <aside className="dashboard-rail" aria-label="Optional next steps">
          <NextStepsPanel steps={nextSteps} onNavigate={onNavigate} />

          <div className="card profile-card">
            <div className="card-header">
              <div className="card-title">Your profile</div>
              <User size={18} />
            </div>
            <div className="progress-row">
              <div className="progress-track">
                <div className="progress-fill" style={{ width: `${Math.round((completeness.filled / completeness.total) * 100)}%` }} />
              </div>
              <div className="progress-value">{completeness.filled}/{completeness.total}</div>
            </div>
            <div className="completeness-checklist">
              {completeness.items.map((it) => (
                <span key={it.label} className={it.done ? "check done" : "check"}>{it.label}</span>
              ))}
            </div>
            <p className="meta profile-hint">
              {profile?.main_goal
                ? `Focus: ${profile.main_goal}`
                : "Add a goal and context — patterns become more useful for your doctor."}
            </p>
            <button type="button" className="secondary compact-btn" onClick={() => onNavigate("context")}>
              {pendingSuggestions > 0 ? `Review ${pendingSuggestions} suggestions` : "Update context"}
            </button>
          </div>
        </aside>
      </div>

      <details className="dashboard-more">
        <summary>
          <span><ShieldCheck size={17} /> Explore data, devices, and the private pilot</span>
          <span>Optional <ChevronDown size={16} /></span>
        </summary>
        <p className="dashboard-more-intro">
          These tools add context, but they are not required for today’s check. Open them when you want to inspect sources or join a real-data pilot.
        </p>
        <div className="dashboard-more-grid">
          <ConnectedSources compact />
          <FrameGlasses compact />
          <PilotCard
            state={pilot}
            demoMode={demoMode}
            busy={pilotBusy}
            error={pilotError}
            onEnroll={onEnrollPilot}
            onWithdraw={onWithdrawPilot}
            onOpenSources={() => onNavigate("datasources")}
          />
        </div>
      </details>
    </section>
  );
}
