import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { ActionLoopResponse, PilotResponse } from "../api";
import { Dashboard } from "./Dashboard";


const actionLoop: ActionLoopResponse = {
  active: null,
  recommendation: {
    id: "stress-sleep",
    eligible: true,
    headline: "High-stress days were followed by poorer sleep",
    action: "Try a short wind-down and note what follows.",
    detail: "A dated personal pattern, not proof of cause.",
    duration_days: 7,
    evidence: {
      date: "2026-07-13",
      quote: "Felt wired after meetings and slept badly.",
      grade: "supported personal signal",
      causal_interpretation: false,
    },
    reason: "Grounded and reversible.",
    disclaimer: "Not medical advice.",
  },
  history_count: 0,
  cadence: { check_in: "daily", review_after_days: 7 },
  privacy: { storage: "local_only", cloud_sync: false, path_exposed: false },
  disclaimer: "Personal observation only — not a diagnosis.",
};

const pilot: PilotResponse = {
  phase: "not_enrolled",
  participant: null,
  progress: {
    consent: false,
    real_local_data: false,
    observation_selected: false,
    seven_day_elapsed: false,
    checkins_recorded: 0,
    helpfulness_recorded: false,
  },
  proof_ready: false,
  target: { participants: 3, minimum_helpful: 2 },
  privacy: { storage: "local_only", identity_collected: false, raw_data_exported: false },
};

describe("Dashboard first useful minute", () => {
  it("puts one evidence-backed action before optional tools and locks the pilot in demo mode", () => {
    render(
      <Dashboard
        demoMode
        briefing={{
          data_footprint: { days_analyzed: 90, data_mode: "demo" },
          top_insights: [{ headline: "Stress and sleep moved together", detail: "Observed, not causal." }],
        }}
        nextSteps={[]}
        actionLoop={actionLoop}
        onStartAction={vi.fn()}
        onCheckInAction={vi.fn()}
        onCloseAction={vi.fn()}
        pilot={pilot}
        onEnrollPilot={vi.fn()}
        onWithdrawPilot={vi.fn()}
        pendingSuggestions={0}
        onNavigate={vi.fn()}
      />
    );

    const focus = screen.getByLabelText("Today’s personal observation");
    const optional = screen.getByText(/explore data, devices, and the private pilot/i).closest("details");
    expect(optional).not.toBeNull();
    expect(focus.compareDocumentPosition(optional!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.getByRole("button", { name: /start private 7-day check/i })).toBeVisible();
    expect(screen.queryByRole("button", { name: /join local pilot/i })).not.toBeInTheDocument();
    expect(screen.getByText(/cannot join the pilot or count as personal evidence/i)).toBeInTheDocument();
  });
});
