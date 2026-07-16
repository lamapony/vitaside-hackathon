import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { WelcomeHero } from "./WelcomeHero";


describe("WelcomeHero", () => {
  it("leads with dated evidence and preserves observational semantics", () => {
    const onPrimaryAction = vi.fn();
    render(
      <WelcomeHero
        displayName="Alex"
        onPrimaryAction={onPrimaryAction}
        nextStep={{
          id: "log-mood",
          priority: 1,
          title: "Log mood",
          detail: "Add one observation.",
          action_label: "Add check-in",
          tab: "capture",
        }}
        briefing={{
          days_analyzed: 14,
          top_insights: [{
            headline: "Short sleep and low mood moved together",
            detail: "An observational pattern—not a forecast or diagnosis.",
            evidence_date: "2026-07-14",
            evidence_quote: "Slept poorly and felt low after lunch.",
          }],
        }}
      />
    );

    expect(screen.getByRole("heading", { name: /short sleep and low mood/i })).toBeVisible();
    expect(screen.getByText(/not a forecast or diagnosis/i)).toBeVisible();
    expect(screen.getByText("2026-07-14")).toBeVisible();
    expect(screen.getByText("Observational")).toBeVisible();

    fireEvent.click(screen.getByRole("button", { name: /add check-in/i }));
    expect(onPrimaryAction).toHaveBeenCalledOnce();
  });
});
