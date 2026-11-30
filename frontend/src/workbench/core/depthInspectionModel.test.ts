import { describe, expect, it } from "vitest";
import type { LithologyInterval } from "../../api/types";
import { intervalAtDepth, readingAtDepth } from "./depthInspectionModel";

const intervals = [
  { id: "upper", from_depth: 0, to_depth: 2 },
  { id: "lower", from_depth: 2, to_depth: 4 },
  { id: "after-gap", from_depth: 6, to_depth: 8 },
] as LithologyInterval[];

describe("depth inspection evidence", () => {
  it("uses the interval below a shared boundary, not the preceding lithology", () => {
    expect(intervalAtDepth(intervals, 2)?.id).toBe("lower");
    expect(intervalAtDepth(intervals, 1.999)?.id).toBe("upper");
  });

  it("keeps gaps empty and includes only the actual final bottom", () => {
    expect(intervalAtDepth(intervals, 4)).toBeNull();
    expect(intervalAtDepth(intervals, 5)).toBeNull();
    expect(intervalAtDepth(intervals, 8)?.id).toBe("after-gap");
    expect(intervalAtDepth(intervals, 8.001)).toBeNull();
    expect(intervalAtDepth([], 0)).toBeNull();
  });

  it("preserves a measured zero and its full precision rather than interpolating", () => {
    expect(readingAtDepth([{ depth: 10, value: 0 }, { depth: 11, value: 98.7654321 }], 10.1))
      .toEqual({ sample: { depth: 10, value: 0 }, distance: expect.closeTo(0.1) });
    expect(readingAtDepth([{ depth: 11, value: 98.7654321 }], 11)?.sample.value).toBe(98.7654321);
  });

  it("does not extrapolate first or last values outside sampled coverage", () => {
    const samples = [{ depth: 10, value: 20 }, { depth: 11, value: 30 }];
    expect(readingAtDepth(samples, 9)).toBeNull();
    expect(readingAtDepth(samples, 12)).toBeNull();
    expect(readingAtDepth(samples, 10)?.sample.value).toBe(20);
  });

  it("shows the actual nearest sample and a large offset across a gap", () => {
    expect(readingAtDepth([{ depth: 0, value: 1 }, { depth: 100, value: 5 }], 40))
      .toEqual({ sample: { depth: 0, value: 1 }, distance: 40 });
  });

  it("rejects non-finite values and does not turn missing data into zero", () => {
    expect(readingAtDepth([], 10)).toBeNull();
    expect(readingAtDepth([{ depth: 10, value: NaN }, { depth: Infinity, value: 1 }], 10)).toBeNull();
  });
});
