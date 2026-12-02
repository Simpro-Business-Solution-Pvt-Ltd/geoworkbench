"""Unit handling for imported log curves.

GeoWorkbench stores every depth in metres and every mapped curve in one canonical unit per family,
so boreholes logged by different contractors (inches vs millimetres, G/CC vs GM/CC vs G\\CC, feet vs
metres) can be compared and correlated directly. The source unit and the factor applied are kept in
the curve metadata so the conversion is traceable.
"""

from dataclasses import dataclass, field

FEET_TO_METRES = 0.3048


def _clean(unit: str | None) -> str:
    return (unit or "").strip().upper().replace(" ", "")


_LENGTH_TO_METRES: dict[str, float] = {
    "": 1.0,
    "M": 1.0,
    "MTR": 1.0,
    "MTRS": 1.0,
    "METER": 1.0,
    "METERS": 1.0,
    "METRE": 1.0,
    "METRES": 1.0,
    "F": FEET_TO_METRES,
    "FT": FEET_TO_METRES,
    "FEET": FEET_TO_METRES,
    "FOOT": FEET_TO_METRES,
    "CM": 0.01,
    "MM": 0.001,
}

# family key -> (canonical unit, {source spelling: factor to canonical})
_CANONICAL: dict[str, tuple[str, dict[str, float]]] = {
    "density": (
        "g/cc",
        {
            "G/CC": 1.0,
            "GM/CC": 1.0,
            "G\\CC": 1.0,
            "GM\\CC": 1.0,
            "G/CM3": 1.0,
            "G/C3": 1.0,
            "GR/CC": 1.0,
            "KG/M3": 0.001,
            "KG/M^3": 0.001,
        },
    ),
    "caliper": (
        "mm",
        {
            "MM": 1.0,
            "CM": 10.0,
            "IN": 25.4,
            "INCH": 25.4,
            "INCHES": 25.4,
            "M": 1000.0,
        },
    ),
    "resistivity": ("ohm.m", {"OHMM": 1.0, "OHM.M": 1.0, "OHM-M": 1.0, "OHM_M": 1.0}),
    # Single point resistance is a resistance in ohms, not a resistivity.
    "point_resistance": ("ohm", {"OHM": 1.0, "OHMS": 1.0}),
    "sp": ("mV", {"MV": 1.0, "V": 1000.0}),
    "inclination": ("deg", {"DEG": 1.0, "DEGREE": 1.0, "DEGREES": 1.0, "DEGS": 1.0}),
    "azimuth": ("deg", {"DEG": 1.0, "DEGREE": 1.0, "DEGREES": 1.0, "DEGS": 1.0}),
    "neutron": ("cps", {"CPS": 1.0}),
    "bed_resolution_density": ("cps", {"CPS": 1.0}),
}

# Gamma is logged either calibrated (API) or as raw counts (CPS). The two cannot be converted
# without the tool calibration, so both are kept and only the spelling is normalised.
_GAMMA_UNITS = {"API": "API", "GAPI": "API", "CPS": "cps", "CPM": "cpm"}

# Physically plausible ranges in the canonical unit; values outside suggest a mislabelled unit.
_PLAUSIBLE: dict[str, tuple[float, float, str]] = {
    "caliper": (25.0, 1000.0, "Caliper values look like inches, not mm. Check the unit in the source file."),
    "density": (0.8, 4.0, "Density values are outside 0.8-4.0 g/cc. Check the unit in the source file."),
}


@dataclass
class UnitResolution:
    unit: str
    factor: float = 1.0
    source_unit: str = ""
    warnings: list[str] = field(default_factory=list)

    @property
    def converted(self) -> bool:
        return self.factor != 1.0


def depth_unit_factor(unit: str | None) -> tuple[float, list[str]]:
    """Factor that turns depths in ``unit`` into metres, plus warnings for unknown units."""
    cleaned = _clean(unit)
    if cleaned in _LENGTH_TO_METRES:
        return _LENGTH_TO_METRES[cleaned], []
    return 1.0, [f'Depth unit "{unit}" is not recognised; depths were stored as metres without conversion.']


def resolve_curve_unit(family_key: str | None, source_unit: str | None, default_unit: str = "") -> UnitResolution:
    raw = (source_unit or "").strip()
    cleaned = _clean(raw)
    if family_key == "gamma":
        return UnitResolution(unit=_GAMMA_UNITS.get(cleaned, raw or default_unit), source_unit=raw)
    canonical = _CANONICAL.get(family_key or "")
    if canonical is None:
        return UnitResolution(unit=raw or default_unit, source_unit=raw)
    unit, factors = canonical
    if not cleaned:
        return UnitResolution(unit=unit, source_unit=raw)
    factor = factors.get(cleaned)
    if factor is None:
        return UnitResolution(
            unit=raw,
            source_unit=raw,
            warnings=[f'Unit "{raw}" is not recognised for {family_key}; values were kept unconverted.'],
        )
    return UnitResolution(unit=unit, factor=factor, source_unit=raw)


def plausibility_warnings(family_key: str | None, unit: str, values: list[float]) -> list[str]:
    check = _PLAUSIBLE.get(family_key or "")
    if check is None or not values:
        return []
    canonical_unit = _CANONICAL[family_key][0]  # type: ignore[index]
    if unit != canonical_unit:
        return []
    low, high, message = check
    ordered = sorted(values)
    median = ordered[len(ordered) // 2]
    if median < low or median > high:
        return [message]
    return []
