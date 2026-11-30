import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, getCurveSampleWindow, isUnauthorizedError } from "./client";

afterEach(() => vi.unstubAllGlobals());

describe("ApiError", () => {
  it("identifies unauthorized responses without treating every error as logout", () => {
    expect(isUnauthorizedError(new ApiError(401, "missing token"))).toBe(true);
    expect(isUnauthorizedError(new ApiError(502, "proxy unavailable"))).toBe(false);
    expect(isUnauthorizedError(new Error("network failed"))).toBe(false);
  });
});

describe("curve window cancellation", () => {
  it("aborts an outstanding raw-sample request rather than waiting for its response", async () => {
    vi.stubGlobal("window", { localStorage: { getItem: () => null } });
    const controller = new AbortController();
    const fetcher = vi.fn((_url: string, init: RequestInit) => new Promise<Response>((_resolve, reject) => {
      init.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")));
    }));
    vi.stubGlobal("fetch", fetcher);
    const result = getCurveSampleWindow(22, "gamma", 627.425, 627.425, null, controller.signal);
    const rejected = expect(result).rejects.toMatchObject({ name: "AbortError" });
    controller.abort();
    await rejected;
    expect(fetcher).toHaveBeenCalledWith(
      "/api/boreholes/22/curves/gamma/samples?from_depth=627.425&to_depth=627.425",
      expect.objectContaining({ signal: controller.signal }),
    );
  });
});
