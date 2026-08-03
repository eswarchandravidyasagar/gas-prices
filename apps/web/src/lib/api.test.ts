import { afterEach, describe, expect, it, vi } from "vitest";
import { fetchNearby } from "@/lib/api";

describe("fetchNearby", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("bounds station results and forwards request cancellation", async () => {
    const controller = new AbortController();
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );
    vi.stubGlobal("fetch", fetchMock);

    await fetchNearby(43.45, -80.49, "regular", 15, controller.signal);

    const [url, options] = fetchMock.mock.calls[0];
    expect(String(url)).toContain("limit=500");
    expect(options.signal).toBe(controller.signal);
  });
});
