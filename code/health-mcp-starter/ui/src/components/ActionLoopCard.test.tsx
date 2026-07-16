import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { ActionLoopResponse } from "../api";
import { ActionLoopCard } from "./ActionLoopCard";


const base: ActionLoopResponse = {
  active: null,
  recommendation: {
    id: "stress-sleep",
    eligible: true,
    headline: "Stress was followed by poorer sleep",
    action: "Try a short wind-down and note what follows.",
    detail: "Observed on 8 exposure days and 20 control days.",
    duration_days: 7,
    evidence: {
      date: "2026-07-12",
      quote: "Felt wired after meetings and slept badly.",
      grade: "supported personal signal",
      causal_interpretation: false,
    },
    reason: "Grounded but non-causal.",
    disclaimer: "Not medical advice.",
  },
  history_count: 0,
  cadence: { check_in: "daily", review_after_days: 7 },
  privacy: { storage: "local_only", cloud_sync: false, path_exposed: false },
  disclaimer: "Personal observation only — not a diagnosis or treatment recommendation.",
};

describe("ActionLoopCard", () => {
  it("starts only an evidence-backed private observation", () => {
    const onStart = vi.fn();
    render(
      <ActionLoopCard
        state={base}
        onStart={onStart}
        onCheckIn={vi.fn()}
        onClose={vi.fn()}
      />
    );

    expect(screen.getByText(/dated source/i)).toHaveTextContent("2026-07-12");
    expect(screen.getByText(/local only/i)).toBeVisible();
    expect(screen.getByText(/what vitaside noticed/i)).toBeVisible();
    expect(screen.getByText(/one thing to try today/i)).toBeVisible();
    expect(screen.getByText(/observed pattern · not causal/i)).toBeVisible();
    expect(screen.getByText(/nothing is shared, changed, or sent automatically/i)).toBeVisible();
    expect(screen.getByText(/not a diagnosis or treatment recommendation/i)).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: /start private 7-day check/i }));
    expect(onStart).toHaveBeenCalledOnce();
  });

  it("records a daily check-in and exposes review when due", () => {
    const onCheckIn = vi.fn();
    const onClose = vi.fn();
    render(
      <ActionLoopCard
        state={{
          ...base,
          recommendation: null,
          active: {
            id: "active-1",
            source_id: "stress-sleep",
            headline: "Stress was followed by poorer sleep",
            action: "Try a short wind-down and note what follows.",
            detail: "Observed, not causal.",
            evidence: base.recommendation!.evidence,
            started_on: "2026-07-08",
            review_on: "2026-07-15",
            checkins: [{ date: "2026-07-14", status: "done" }],
            status: "review_due",
            day_number: 7,
            completed_days: 1,
            recorded_days: 1,
            today_checkin: null,
            prompt: "Did you try this small action today?",
          },
        }}
        onStart={vi.fn()}
        onCheckIn={onCheckIn}
        onClose={onClose}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: /done today/i }));
    expect(onCheckIn).toHaveBeenCalledWith("done");
    const finish = screen.getByRole("button", { name: /finish and save rating/i });
    expect(finish).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: /5 out of 5/i }));
    fireEvent.click(finish);
    expect(onClose).toHaveBeenCalledWith(5);
  });

  it("does not offer start when evidence quality is insufficient", () => {
    render(
      <ActionLoopCard
        state={{
          ...base,
          recommendation: {
            ...base.recommendation!,
            eligible: false,
            reason: "The cited excerpt has low parser confidence; review it before acting.",
          },
        }}
        onStart={vi.fn()}
        onCheckIn={vi.fn()}
        onClose={vi.fn()}
      />
    );

    expect(screen.queryByRole("button", { name: /start private/i })).not.toBeInTheDocument();
    expect(screen.getByText(/low parser confidence/i)).toBeVisible();
  });

  it("does not invent an action when no eligible evidence is available", () => {
    const onOpenSources = vi.fn();
    render(
      <ActionLoopCard
        state={{ ...base, recommendation: null }}
        onStart={vi.fn()}
        onCheckIn={vi.fn()}
        onClose={vi.fn()}
        onOpenSources={onOpenSources}
      />
    );

    expect(screen.getByRole("heading", { name: /no safe action yet/i })).toBeVisible();
    expect(screen.getByText(/will not fill the gap with a generic health tip/i)).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: /review connected data/i }));
    expect(onOpenSources).toHaveBeenCalledOnce();
  });
});
