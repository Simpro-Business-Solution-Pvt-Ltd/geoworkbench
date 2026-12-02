import type { CurveSample, LithologyInterval } from "../../api/types";

export function intervalAtDepth(intervals: LithologyInterval[], depth: number): LithologyInterval | null {
  const containing = intervals.find((interval) => interval.from_depth <= depth && depth < interval.to_depth);
  if (containing) return containing;
  const bottom = Math.max(-Infinity, ...intervals.map((interval) => interval.to_depth));
  return depth === bottom ? intervals.find((interval) => interval.to_depth === depth) ?? null : null;
}

/** Point windows contain the measured samples immediately before/after the requested depth. */
export function readingAtDepth(samples: CurveSample[], depth: number) {
  const valid = samples.filter((sample) => Number.isFinite(sample.depth) && Number.isFinite(sample.value));
  if (!valid.length) return null;
  const exact = valid.find((sample) => Math.abs(sample.depth - depth) < 0.000001);
  if (exact) return { sample: exact, distance: 0 };
  // Do not present a curve's first/last value as a measurement beyond its coverage.
  if (!valid.some((sample) => sample.depth < depth) || !valid.some((sample) => sample.depth > depth)) return null;
  const sample = valid.reduce((best, item) =>
    Math.abs(item.depth - depth) < Math.abs(best.depth - depth) ? item : best,
  );
  return { sample, distance: Math.abs(sample.depth - depth) };
}

/** Import-time unit warnings for a curve, e.g. caliper values that look like inches under an mm label. */
export function curveUnitWarnings(curve: { curve_metadata?: Record<string, unknown> | null }): string[] {
  const warnings = curve.curve_metadata?.unit_warnings;
  return Array.isArray(warnings) ? warnings.filter((item): item is string => typeof item === "string") : [];
}

export function formatReading(value: number): string {
  return new Intl.NumberFormat("en", { maximumSignificantDigits: 6 }).format(value);
}
