import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ConnectedSources } from "./ConnectedSources";


afterEach(() => {
  vi.unstubAllGlobals();
});

describe("ConnectedSources", () => {
  it("renders source totals and the proactive doctor-device state", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        sources: [
          { id: "omi", label: "Omi notes", status: "connected", events: 12 },
          { id: "doctor_device", label: "Doctor device", status: "active", events: 3, proactive: true }
        ],
        doctor_device_active: true
      })
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<ConnectedSources />);

    expect(await screen.findByText("15 data points")).toBeVisible();
    expect(screen.getByText("Omi notes")).toBeVisible();
    expect(screen.getByText(/Doctor-prescribed device active/)).toBeVisible();
    expect(fetchMock).toHaveBeenCalledWith("/api/multi-source");
  });

  it("fails closed without crashing when the endpoint is unavailable", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
    const { container } = render(<ConnectedSources />);

    await vi.waitFor(() => expect(container).toBeEmptyDOMElement());
  });
});
