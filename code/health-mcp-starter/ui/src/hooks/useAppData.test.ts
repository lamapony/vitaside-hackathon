import { describe, expect, it } from "vitest";

import { loadInitialSnapshot } from "./useAppData";


describe("loadInitialSnapshot", () => {
  it("keeps the app usable when only optional endpoints fail", async () => {
    const fetcher = async <T,>(url: string): Promise<T> => {
      if (url.includes("user-context") || url.includes("questions")) {
        throw new Error("optional endpoint offline");
      }
      const payloads: Record<string, unknown> = {
        "/api/briefing": { one_liner: "Local summary" },
        "/api/timeline": { count: 0, entries: [] },
        "/api/sidecar": { name: "demo" },
        "/api/condition-packs": { packs: [{ id: "migraine", name: "Migraine", description: "" }] },
        "/api/next-steps?condition_id=migraine": { steps: [] }
      };
      return payloads[url] as T;
    };

    const result = await loadInitialSnapshot(fetcher);
    expect(result.coreLoaded).toBe(true);
    expect(result.failures).toEqual(["user-context", "questions"]);
    expect(result.briefing?.one_liner).toBe("Local summary");
  });

  it("marks startup fatal only when every core endpoint fails", async () => {
    const fetcher = async <T,>(url: string): Promise<T> => {
      if (["/api/briefing", "/api/timeline", "/api/sidecar"].includes(url)) {
        throw new Error("core endpoint offline");
      }
      if (url === "/api/condition-packs") return { packs: [] } as T;
      if (url === "/api/user-context") return { context: { profile: {}, conditions: [], medications: [], goals: [], manual_logs: [] }, summary: {} } as T;
      return { steps: [], questions: [] } as T;
    };

    const result = await loadInitialSnapshot(fetcher);
    expect(result.coreLoaded).toBe(false);
    expect(result.failures).toEqual(expect.arrayContaining(["briefing", "timeline", "sidecar"]));
  });
});
