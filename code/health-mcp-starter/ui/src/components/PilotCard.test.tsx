import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { PilotResponse } from "../api";
import { PilotCard } from "./PilotCard";


const notEnrolled: PilotResponse = {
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

describe("PilotCard", () => {
  it("requires every explicit consent before local enrollment", () => {
    const onEnroll = vi.fn();
    render(
      <PilotCard
        state={notEnrolled}
        onEnroll={onEnroll}
        onWithdraw={vi.fn()}
        onOpenSources={vi.fn()}
      />
    );
    const join = screen.getByRole("button", { name: /join local pilot/i });
    expect(join).toBeDisabled();
    const checkboxes = screen.getAllByRole("checkbox");
    checkboxes.slice(0, 3).forEach((checkbox) => fireEvent.click(checkbox));
    expect(join).toBeDisabled();
    fireEvent.click(checkboxes[3]);
    expect(join).toBeEnabled();
    fireEvent.click(join);
    expect(onEnroll).toHaveBeenCalledOnce();
  });

  it("never lets sample data enroll as real personal evidence", () => {
    const onOpenSources = vi.fn();
    render(
      <PilotCard
        state={notEnrolled}
        demoMode
        onEnroll={vi.fn()}
        onWithdraw={vi.fn()}
        onOpenSources={onOpenSources}
      />
    );

    expect(screen.getByText(/sample data/i)).toBeVisible();
    expect(screen.getByText(/cannot join the pilot or count as personal evidence/i)).toBeVisible();
    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /join local pilot/i })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /see local data setup/i }));
    expect(onOpenSources).toHaveBeenCalledOnce();
  });

  it("shows honest real-data progress and links to setup", () => {
    const onOpenSources = vi.fn();
    render(
      <PilotCard
        state={{
          ...notEnrolled,
          phase: "needs_real_data",
          participant: {
            id: "opaque-id",
            enrolled_on: "2026-07-15",
            ends_on: "2026-07-29",
            days_remaining: 14,
          },
          progress: { ...notEnrolled.progress, consent: true },
        }}
        onEnroll={vi.fn()}
        onWithdraw={vi.fn()}
        onOpenSources={onOpenSources}
      />
    );
    fireEvent.click(screen.getByRole("button", { name: /connect real local data/i }));
    expect(onOpenSources).toHaveBeenCalledOnce();
    expect(screen.queryByRole("link", { name: /export de-identified proof/i })).not.toBeInTheDocument();
  });

  it("offers only the de-identified proof after qualification", () => {
    render(
      <PilotCard
        state={{
          ...notEnrolled,
          phase: "completed",
          participant: {
            id: "opaque-id",
            enrolled_on: "2026-07-15",
            ends_on: "2026-07-29",
            days_remaining: 7,
          },
          progress: {
            consent: true,
            real_local_data: true,
            observation_selected: true,
            seven_day_elapsed: true,
            checkins_recorded: 5,
            helpfulness_recorded: true,
          },
          proof_ready: true,
        }}
        onEnroll={vi.fn()}
        onWithdraw={vi.fn()}
        onOpenSources={vi.fn()}
      />
    );
    const link = screen.getByRole("link", { name: /export de-identified proof/i });
    expect(link).toHaveAttribute("href", "/api/pilot/evidence");
    expect(screen.getByText(/no name, raw health data, excerpts, notes, or file paths/i)).toBeVisible();
  });

  it("offers generic calendar reminders only while an observation is active", () => {
    render(
      <PilotCard
        state={{
          ...notEnrolled,
          phase: "observing",
          participant: {
            id: "opaque-id",
            enrolled_on: "2026-07-15",
            ends_on: "2026-07-29",
            days_remaining: 13,
          },
          progress: {
            ...notEnrolled.progress,
            consent: true,
            real_local_data: true,
            observation_selected: true,
            checkins_recorded: 1,
          },
        }}
        onEnroll={vi.fn()}
        onWithdraw={vi.fn()}
        onOpenSources={vi.fn()}
      />
    );
    const link = screen.getByRole("link", { name: /add 7 private reminders/i });
    expect(link).toHaveAttribute("href", "/api/pilot/reminders.ics");
    expect(screen.getByText(/generic dates only/i)).toBeVisible();
  });
});
