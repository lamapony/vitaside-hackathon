import { Briefing, Sidecar } from "../api";
import { Database, LockKeyhole, ShieldCheck } from "lucide-react";

type Props = {
  briefing?: Briefing;
  sidecar?: Sidecar;
  displayName?: string;
};

function greeting(name?: string) {
  const h = new Date().getHours();
  const part = h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
  return name ? `${part}, ${name}` : part;
}

export function WelcomeHero({ briefing, sidecar, displayName }: Props) {
  const footprint = briefing?.data_footprint;
  const days = footprint?.days_analyzed ?? briefing?.days_analyzed ?? 0;
  const isDemo = footprint?.data_mode === "demo";
  const observations = briefing?.top_insights?.length ?? 0;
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
          <p className="welcome-sub">One grounded observation. One small next step. You stay in control.</p>
        </div>
      </header>

      <div className="briefing-trust" aria-label="Data used for this brief">
        <span className={isDemo ? "trust-item demo" : "trust-item private"}>
          {isDemo ? <Database size={15} /> : <LockKeyhole size={15} />}
          <small>Data mode</small>
          <strong>{isDemo ? "Sample preview" : "Private on this device"}</strong>
        </span>
        <span className="trust-item">
          <ShieldCheck size={15} />
          <small>Reviewed</small>
          <strong>{days ? `${days} days` : "Dated notes"}</strong>
        </span>
        <span className="trust-item">
          <Database size={15} />
          <small>Patterns found</small>
          <strong>{observations || "None yet"}</strong>
        </span>
        <span className="trust-item">
          <LockKeyhole size={15} />
          <small>Access</small>
          <strong>{sidecar?.name ? "Scoped and logged" : "Local only"}</strong>
        </span>
      </div>
    </div>
  );
}
