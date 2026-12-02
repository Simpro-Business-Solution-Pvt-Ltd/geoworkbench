import { describe, expect, it } from "vitest";

import { generateDepthTicks } from "../workbench/core/ticks";
import {
  convertCurveReading,
  DEFAULT_USER_PREFERENCES,
  formatDepthFixed,
  formatDepthRange,
  normalizeUserPreferences,
} from "./userPreferences";

const metric = DEFAULT_USER_PREFERENCES;
const feet = { ...DEFAULT_USER_PREFERENCES, depthUnit: "ft" as const };

describe("depth display", () => {
  it("shows stored metres in the chosen depth unit", () => {
    expect(formatDepthFixed(100, metric)).toBe("100.00 m");
    expect(formatDepthFixed(30.48, feet)).toBe("100.00 ft");
    expect(formatDepthRange(30.48, 60.96, feet)).toBe("100.00–200.00 ft");
  });

  it("puts depth ticks on round feet when the depth unit is feet", () => {
    const ticks = generateDepthTicks({
      fromDepth: 0,
      toDepth: 30.48,
      targetPixelSpacing: 40,
      pixelsPerMeter: 10,
      unitFactor: 1 / 0.3048,
      unitLabel: "ft",
    });
    expect(ticks.at(-1)?.label).toBe("100ft");
    expect(ticks.at(-1)?.depth).toBeCloseTo(30.48, 6);
  });
});

describe("curve readings", () => {
  it("converts density to the density preference", () => {
    expect(convertCurveReading(2.45, "g/cc", { ...metric, densityUnit: "kg/m3" })).toEqual({ value: 2450, unit: "kg/m3" });
    expect(convertCurveReading(2.45, "g/cc", metric)).toEqual({ value: 2.45, unit: "g/cc" });
  });

  it("converts caliper to the hole size preference", () => {
    const inches = convertCurveReading(152.4, "mm", { ...metric, lengthUnit: "in" });
    expect(inches.unit).toBe("in");
    expect(inches.value).toBeCloseTo(6, 6);
  });

  it("leaves other curves in their stored unit", () => {
    expect(convertCurveReading(85, "API", { ...metric, lengthUnit: "in", densityUnit: "kg/m3" })).toEqual({ value: 85, unit: "API" });
  });

  it("treats the legacy length unit default as millimetres", () => {
    expect(normalizeUserPreferences({ lengthUnit: "m" }).lengthUnit).toBe("mm");
    expect(normalizeUserPreferences({ lengthUnit: "in" }).lengthUnit).toBe("in");
  });
});
