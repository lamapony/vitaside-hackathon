import { NextStep } from "../api";
import type { TabId } from "./Sidebar";
import { ArrowRight } from "lucide-react";

type Props = {
  steps: NextStep[];
  onNavigate: (tab: TabId) => void;
};

const KIND_LABEL: Record<string, string> = {
  setup: "Setup",
  insight: "Observation",
  track: "Track",
  visit: "Visit prep",
  review: "Review",
  pattern: "Pattern",
  analysis: "Analysis"
};

function kindLabel(kind?: string): string {
  const k = kind ?? "review";
  return KIND_LABEL[k] ?? k.charAt(0).toUpperCase() + k.slice(1);
}

export function NextStepsPanel({ steps, onNavigate }: Props) {
  if (!steps.length) return null;

  return (
    <section className="next-steps-panel">
      <div className="next-steps-heading">
        <p className="eyebrow">Next best action</p>
        <div className="card-title">What to do next</div>
      </div>

      <div className="next-step-list">
        {steps.map((step, index) => (
          <div key={step.id} className={index === 0 ? "next-step-card primary-step" : "next-step-card"}>
            <div className="next-step-row">
              <div className="step-index">{index + 1}</div>
              <div className="next-step-content">
                <div className="next-step-heading">
                  <span className="pill">{kindLabel(step.kind)}</span>
                  <strong>{step.title}</strong>
                </div>
                <div className="next-step-detail">{step.detail}</div>
                {step.evidence_quote && (
                  <div className="evidence next-step-evidence">
                    {step.evidence_quote}
                  </div>
                )}
                <button
                  type="button"
                  onClick={() => onNavigate(step.tab as TabId)}
                  className={index === 0 ? "next-step-action primary" : "action-link"}
                >
                  {step.action_label} <ArrowRight size={14} />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
