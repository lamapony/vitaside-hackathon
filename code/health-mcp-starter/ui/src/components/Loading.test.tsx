import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ErrorBox, PartialErrorBanner } from "./Loading";


describe("API error feedback", () => {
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
    render(<ErrorBox message="Local API is unavailable" />);
    expect(screen.getByRole("alert")).toHaveTextContent("Local API is unavailable");
  });
});
