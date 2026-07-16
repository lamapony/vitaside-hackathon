import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { WelcomeHero } from "./WelcomeHero";


describe("WelcomeHero", () => {
  it("explains the data footprint and demo boundary before analysis", () => {
    render(
      <WelcomeHero
        displayName="Alex"
        sidecar={{ name: "sleep-sidecar", expires_at: "2026-08-01", allowed_scopes: [], tools: [], audit: { entries: 0 } }}
        briefing={{
          data_footprint: { days_analyzed: 14, data_mode: "demo" },
          top_insights: [{
            headline: "Short sleep and low mood moved together",
            detail: "An observational pattern—not a forecast or diagnosis.",
            evidence_date: "2026-07-14",
            evidence_quote: "Slept poorly and felt low after lunch.",
          }],
        }}
      />
    );

    expect(screen.getByRole("heading", { name: /alex/i })).toBeVisible();
    expect(screen.getByText(/one grounded observation/i)).toBeVisible();
    expect(screen.getByText("Sample preview")).toBeVisible();
    expect(screen.getByText("14 days")).toBeVisible();
    expect(screen.getByText("1")).toBeVisible();
    expect(screen.getByText("Scoped and logged")).toBeVisible();
  });
});
