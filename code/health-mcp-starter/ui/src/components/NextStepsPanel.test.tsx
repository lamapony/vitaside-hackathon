import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { NextStepsPanel } from "./NextStepsPanel";


describe("NextStepsPanel", () => {
  it("navigates to the tab selected by a recommended action", () => {
    const onNavigate = vi.fn();
    render(
      <NextStepsPanel
        onNavigate={onNavigate}
        steps={[{
          id: "review-pattern",
          priority: 1,
          title: "Review the sleep pattern",
          detail: "Inspect the evidence before acting.",
          action_label: "Open analysis",
          tab: "smart",
          kind: "analysis",
          evidence_quote: "Tracked after a poor-sleep night."
        }]}
      />
    );

    expect(screen.getByText("Tracked after a poor-sleep night.")).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: /open analysis/i }));
    expect(onNavigate).toHaveBeenCalledOnce();
    expect(onNavigate).toHaveBeenCalledWith("smart");
  });

  it("does not reserve empty dashboard space", () => {
    const { container } = render(<NextStepsPanel steps={[]} onNavigate={vi.fn()} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("keeps additional paths behind progressive disclosure", () => {
    render(
      <NextStepsPanel
        onNavigate={vi.fn()}
        steps={[
          { id: "one", priority: 1, title: "First path", detail: "First detail", action_label: "Open first", tab: "smart" },
          { id: "two", priority: 2, title: "Second path", detail: "Second detail", action_label: "Open second", tab: "context" },
          { id: "three", priority: 3, title: "Third path", detail: "Third detail", action_label: "Open third", tab: "datasources" },
        ]}
      />
    );

    expect(screen.getByText("First path")).toBeVisible();
    expect(screen.getByText(/show 2 more options/i)).toBeVisible();
  });
});
