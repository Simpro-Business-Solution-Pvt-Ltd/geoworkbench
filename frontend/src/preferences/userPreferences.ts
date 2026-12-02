export type UnitSystem = "metric" | "mining_metric" | "imperial" | "custom";
export type DepthUnit = "m" | "ft";
/** Unit for hole-size curves such as caliper. "m" and "ft" are legacy values from before it was applied. */
export type LengthUnit = "m" | "cm" | "mm" | "ft" | "in";
export type CoordinateUnit = "m" | "ft";
export type DensityUnit = "g/cc" | "kg/m3";

export type UserPreferences = {
  unitSystem: UnitSystem;
  depthUnit: DepthUnit;
  lengthUnit: LengthUnit;
  coordinateUnit: CoordinateUnit;
  densityUnit: DensityUnit;
  timezone: string;
  dateFormat: "locale" | "iso";
  numberFormat: "en-IN" | "en-US";
};

export const DEFAULT_USER_PREFERENCES: UserPreferences = {
  unitSystem: "mining_metric",
  depthUnit: "m",
  lengthUnit: "mm",
  coordinateUnit: "m",
  densityUnit: "g/cc",
  timezone: "Asia/Kolkata",
  dateFormat: "locale",
  numberFormat: "en-IN",
};

export function normalizeUserPreferences(value: Partial<UserPreferences> | null | undefined): UserPreferences {
  const preferences = {
    ...DEFAULT_USER_PREFERENCES,
    ...(value ?? {}),
  };
  // Length unit did nothing until it was applied to caliper readings; saved profiles carry the old "m"
  // default, which would show a 150 mm hole as 0.15 m, so legacy values fall back to millimetres.
  if (preferences.lengthUnit === "m" || preferences.lengthUnit === "ft") {
    preferences.lengthUnit = "mm";
  }
  return preferences;
}

export function formatNumber(value: number, preferences: UserPreferences, maximumFractionDigits = 2) {
  return new Intl.NumberFormat(preferences.numberFormat, {
    maximumFractionDigits,
  }).format(value);
}

export function formatDateTimeWithPreferences(value: string | null | undefined, preferences: UserPreferences): string {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "-";
  if (preferences.dateFormat === "iso") {
    return date.toISOString();
  }
  return date.toLocaleString(preferences.numberFormat, { timeZone: preferences.timezone });
}

export function formatDepth(valueMeters: number | null | undefined, preferences: UserPreferences) {
  if (typeof valueMeters !== "number" || !Number.isFinite(valueMeters)) return "-";
  if (preferences.depthUnit === "ft") {
    return `${formatNumber(valueMeters * 3.280839895, preferences, 2)} ft`;
  }
  return `${formatNumber(valueMeters, preferences, 2)} m`;
}

export function formatMeasurement(
  value: number | null | undefined,
  sourceUnit: string | null | undefined,
  targetUnit: string | null | undefined,
  preferences: UserPreferences,
) {
  if (typeof value !== "number" || !Number.isFinite(value)) return "-";
  const converted = convertMeasurement(value, sourceUnit, targetUnit);
  return `${formatNumber(converted.value, preferences, 2)} ${converted.unit}`;
}

const METRES_PER_UNIT: Record<string, number> = { m: 1, cm: 0.01, mm: 0.001, ft: 0.3048, in: 0.0254 };

export function convertMeasurement(value: number, sourceUnit: string | null | undefined, targetUnit: string | null | undefined) {
  const source = normalizeUnit(sourceUnit);
  const target = normalizeUnit(targetUnit) || source;
  if (!source || !target || source === target) return { value, unit: source || target || "" };
  if (source in METRES_PER_UNIT && target in METRES_PER_UNIT) {
    return { value: (value * METRES_PER_UNIT[source]) / METRES_PER_UNIT[target], unit: target };
  }
  if (source === "g/cc" && target === "kg/m3") return { value: value * 1000, unit: "kg/m3" };
  if (source === "kg/m3" && target === "g/cc") return { value: value / 1000, unit: "g/cc" };
  return { value, unit: sourceUnit || targetUnit || "" };
}

/** Display units per stored metre for the chosen depth unit. Depths are always stored in metres. */
export function depthUnitFactor(preferences: Pick<UserPreferences, "depthUnit">): number {
  return preferences.depthUnit === "ft" ? 1 / METRES_PER_UNIT.ft : 1;
}

export function toDisplayDepth(valueMeters: number, preferences: Pick<UserPreferences, "depthUnit">): number {
  return valueMeters * depthUnitFactor(preferences);
}

/** Fixed-precision depth with its unit, for rulers, readouts and tooltips. */
export function formatDepthFixed(
  valueMeters: number | null | undefined,
  preferences: Pick<UserPreferences, "depthUnit">,
  digits = 2,
): string {
  if (typeof valueMeters !== "number" || !Number.isFinite(valueMeters)) return "-";
  return `${toDisplayDepth(valueMeters, preferences).toFixed(digits)} ${preferences.depthUnit}`;
}

/** Depth range such as "12.40–13.10 m" in the chosen depth unit. */
export function formatDepthRange(
  fromMeters: number,
  toMeters: number,
  preferences: Pick<UserPreferences, "depthUnit">,
  digits = 2,
): string {
  const factor = depthUnitFactor(preferences);
  return `${(fromMeters * factor).toFixed(digits)}–${(toMeters * factor).toFixed(digits)} ${preferences.depthUnit}`;
}

const HOLE_SIZE_UNITS = new Set(["mm", "cm", "in"]);

/**
 * Converts a stored curve reading to the user's display units: density follows the density preference and
 * hole-size curves (caliper, stored in mm) follow the length preference. Other curves keep their unit.
 */
export function convertCurveReading(
  value: number,
  unit: string | null | undefined,
  preferences: Pick<UserPreferences, "densityUnit" | "lengthUnit">,
): { value: number; unit: string } {
  const normalized = normalizeUnit(unit);
  if (normalized === "g/cc" || normalized === "kg/m3") {
    return convertMeasurement(value, normalized, preferences.densityUnit);
  }
  if (HOLE_SIZE_UNITS.has(normalized)) {
    return convertMeasurement(value, normalized, preferences.lengthUnit);
  }
  return { value, unit: unit ?? "" };
}

export function curveDisplayUnit(
  unit: string | null | undefined,
  preferences: Pick<UserPreferences, "densityUnit" | "lengthUnit">,
): string {
  return convertCurveReading(1, unit, preferences).unit;
}

function normalizeUnit(unit: string | null | undefined) {
  const value = String(unit ?? "").trim().toLowerCase();
  if (!value) return "";
  if (["meter", "metre", "meters", "metres"].includes(value)) return "m";
  if (["f", "feet", "foot"].includes(value)) return "ft";
  if (["inch", "inches"].includes(value)) return "in";
  if (["g/cc", "gm/cc", "g\\cc", "g/cm3", "g/cm^3"].includes(value)) return "g/cc";
  if (["kg/m3", "kg/m^3"].includes(value)) return "kg/m3";
  return value;
}
