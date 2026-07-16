import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DashboardSkeleton } from "./DashboardSkeleton";
import { ErrorBox, Loading, PartialErrorBanner } from "./Loading";


describe("API error feedback", () => {
  it("announces loading without exposing decorative skeletons", () => {
    render(<Loading />);
    expect(screen.getByRole("status")).toHaveTextContent(/loading local patterns/i);

    render(<DashboardSkeleton />);
    expect(screen.getByRole("status", { name: /building today’s private brief/i })).toBeVisible();
  });

  it("maps failed endpoint names to user-facing labels", () => {
    render(<PartialErrorBanner endpoints={["briefing", "user-context"]} />);

    expect(screen.getByRole("status")).toHaveTextContent("Some data is unavailable");
    expect(screen.getByRole("status")).toHaveTextContent("summary, your context");
  });

  it("renders nothing when all endpoints are available", () => {
    const { container } = render(<PartialErrorBanner endpoints={[]} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("announces blocking errors as alerts", () => {
    const onRetry = vi.fn();
    render(<ErrorBox message="Local API is unavailable" onRetry={onRetry} />);
    expect(screen.getByRole("alert")).toHaveTextContent("Local API is unavailable");
    expect(screen.getByText(/was not changed or uploaded/i)).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: /try again/i }));
    expect(onRetry).toHaveBeenCalledOnce();
  });
});
