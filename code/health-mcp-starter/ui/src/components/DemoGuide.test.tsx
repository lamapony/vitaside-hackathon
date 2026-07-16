import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { DemoGuide } from "./DemoGuide";


afterEach(() => {
  vi.restoreAllMocks();
});

describe("DemoGuide", () => {
  it("keeps the dashboard visible until the user explicitly opens the tour", () => {
    vi.spyOn(window, "scrollTo").mockImplementation(() => undefined);
    render(<DemoGuide onNavigate={vi.fn()} />);

    expect(screen.queryByRole("region", { name: /judges' quick tour/i })).not.toBeInTheDocument();

    act(() => window.dispatchEvent(new Event("vitaside:open-demo-guide")));
    expect(screen.getByRole("region", { name: /judges' quick tour/i })).toBeVisible();

    fireEvent.click(screen.getByRole("button", { name: /dismiss tour/i }));
    expect(screen.queryByRole("region", { name: /judges' quick tour/i })).not.toBeInTheDocument();
  });
});
