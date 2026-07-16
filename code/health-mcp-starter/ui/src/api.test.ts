import { describe, expect, it, vi } from "vitest";

import { getJson, signalLabel } from "./api";


describe("API client", () => {
  it("uses readable labels while preserving unknown signals", () => {
    expect(signalLabel("mood_low")).toBe("Low mood");
    expect(signalLabel("custom_signal")).toBe("custom signal");
  });

  it("rejects non-success HTTP responses", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      status: 503,
      statusText: "Unavailable"
    }));

    await expect(getJson("/api/briefing")).rejects.toThrow("503 Unavailable");
    vi.unstubAllGlobals();
  });

  it("rejects error envelopes returned with HTTP 200", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ error: "adapter_unavailable", message: "Optional source is offline" })
    }));

    await expect(getJson("/api/source")).rejects.toThrow("Optional source is offline");
    vi.unstubAllGlobals();
  });
});
