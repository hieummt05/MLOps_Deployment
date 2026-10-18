import { describe, expect, it } from "vitest";
import { formatLatency, formatPercent, NO_METRIC } from "./metrics";

describe("real and unavailable metrics", () => {
  it.each([null, undefined, NaN, Infinity])(
    "does not fabricate %s",
    (value) => {
      expect(formatPercent(value)).toBe(NO_METRIC);
      expect(formatLatency(value)).toBe(NO_METRIC);
    },
  );
  it("preserves legitimate zeroes and measured values", () => {
    expect(formatPercent(0)).toBe("0.0%");
    expect(formatPercent(0.95)).toBe("95.0%");
    expect(formatPercent(95)).toBe("95.0%");
    expect(formatLatency(0)).toBe("0ms");
    expect(formatLatency(12.5)).toBe("12.5ms");
  });
});
