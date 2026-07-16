import { Briefing, NextStep, Sidecar } from "../api";
import { ArrowRight, ShieldCheck } from "lucide-react";

type Props = {
  briefing?: Briefing;
  sidecar?: Sidecar;
  displayName?: string;
  nextStep?: NextStep;
  onPrimaryAction?: () => void;
};

function greeting(name?: string) {
  const h = new Date().getHours();
  const part = h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
  return name ? `${part}, ${name}` : part;
}

export function WelcomeHero({ briefing, sidecar, displayName, nextStep, onPrimaryAction }: Props) {
  const footprint = briefing?.data_footprint;
  const days = footprint?.days_analyzed ?? briefing?.days_analyzed ?? 0;
  const isDemo = footprint?.data_mode === "demo";
  const oneLiner = briefing?.one_liner ?? briefing?.top_insights?.[0]?.headline;
  const top = briefing?.top_insights?.[0];
  const evidenceLabel = top?.low_quality_evidence
    ? "Limited evidence"
    : top?.high_confidence_insight
      ? "Stronger evidence"
      : "Observational";
  const today = new Intl.DateTimeFormat("en", {
    weekday: "long",
    month: "long",
    day: "numeric",
  }).format(new Date());

  return (
    <div className="welcome-hero">
      <header className="briefing-header">
        <div>
          <p className="welcome-date">{today}</p>
          <h1 className="welcome-greeting">{greeting(displayName)}.</h1>
          <p className="welcome-sub">Your health evidence, distilled into the next useful decision.</p>
        </div>
        {nextStep && onPrimaryAction && (
          <button type="button" className="welcome-cta secondary" onClick={onPrimaryAction}>
            {nextStep.action_label || nextStep.title} <ArrowRight size={16} />
          </button>
        )}
      </header>

      <article className="primary-insight">
        <div className="primary-insight-kicker">
          <span><i /> Worth noticing</span>
          <span>{days ? `${days}-day window` : "Latest evidence"}</span>
        </div>
        <h2>{oneLiner ?? "Your health patterns — from your notes, not the internet"}</h2>
        <p className="primary-insight-detail">
          {top?.detail ?? "VitaSide reads local notes and wearables, then surfaces dated, non-causal patterns for review."}
        </p>
        {top?.evidence_quote && <blockquote>{top.evidence_quote}</blockquote>}
        <div className="primary-insight-meta">
          <div className="evidence-facts">
            <span><small>Tracked</small><strong>{days || "—"} days</strong></span>
            <span><small>Observations</small><strong>{briefing?.top_insights?.length ?? 0}</strong></span>
            <span><small>Evidence date</small><strong>{top?.evidence_date ?? "Dated notes"}</strong></span>
          </div>
          <span className={top?.low_quality_evidence ? "evidence-grade limited" : "evidence-grade"}>
            {evidenceLabel}
          </span>
        </div>
      </article>

      <div className="briefing-trust">
        <span><ShieldCheck size={14} /> Local-first</span>
        <span>{sidecar?.name ?? "Scoped sidecar"} active</span>
        {isDemo && <span className="demo-label">Sample data</span>}
      </div>
    </div>
  );
}
