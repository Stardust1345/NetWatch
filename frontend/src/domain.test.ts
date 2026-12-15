import { describe, expect, it } from "vitest";
import { formatLatency, summarizeTargets, type Target } from "./domain";

const target = (status: "up" | "down" | null): Target => ({
  id: 1,
  name: "Web",
  kind: "http",
  address: "https://example.com",
  record_type: null,
  interval_seconds: 60,
  timeout_seconds: 5,
  latest_result: status
    ? {
        checked_at: "2026-01-01T00:00:00Z",
        status,
        duration_ms: 10,
        details: {},
        error: null,
      }
    : null,
});

describe("dashboard summaries", () => {
  it("counts up, down, and not-yet-checked targets separately", () => {
    expect(
      summarizeTargets([target("up"), target("down"), target(null)]),
    ).toEqual({
      up: 1,
      down: 1,
      unknown: 1,
    });
  });

  it("formats measured latency without inventing a value", () => {
    expect(formatLatency(81.4)).toBe("81 ms");
    expect(formatLatency(1250)).toBe("1.25 s");
    expect(formatLatency(undefined)).toBe("—");
  });
});
