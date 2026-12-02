"""Normalise units of curves imported before unit handling existed.

Earlier imports stored each LAS unit exactly as written, so one curve family carried several spellings
(G/CC, GM/CC, G\\CC) and caliper was stored in both inches and millimetres. This converts stored
curves to the canonical units now applied on import (see app/services/curve_units.py), keeps the
source unit and factor in curve_metadata, and flags caliper/density values that are implausible for
their label. Curves that were already converted (metadata has unit_normalised) are skipped.

Depths imported from feet-indexed files cannot be recognised after the fact, so they are not touched.

Revision ID: 0018_normalise_curve_units
Revises: 0017_source_file_photo_idempotency
"""
import json

from alembic import op
import sqlalchemy as sa

revision = "0018_normalise_curve_units"
down_revision = "0017_source_file_photo_idempotency"
branch_labels = None
depends_on = None

# Frozen copy of the import rules at the time of this migration.
_CANONICAL: dict[str, tuple[str, dict[str, float]]] = {
    "density": ("g/cc", {"G/CC": 1.0, "GM/CC": 1.0, "G\\CC": 1.0, "GM\\CC": 1.0, "G/CM3": 1.0, "G/C3": 1.0, "KG/M3": 0.001}),
    "caliper": ("mm", {"MM": 1.0, "CM": 10.0, "IN": 25.4, "INCH": 25.4, "INCHES": 25.4}),
    "resistivity": ("ohm.m", {"OHMM": 1.0, "OHM.M": 1.0, "OHM-M": 1.0, "OHM_M": 1.0}),
    "point_resistance": ("ohm", {"OHM": 1.0, "OHMS": 1.0}),
    "sp": ("mV", {"MV": 1.0}),
    "inclination": ("deg", {"DEG": 1.0, "DEGREE": 1.0, "DEGREES": 1.0}),
    "azimuth": ("deg", {"DEG": 1.0, "DEGREE": 1.0, "DEGREES": 1.0}),
    "neutron": ("cps", {"CPS": 1.0}),
    "bed_resolution_density": ("cps", {"CPS": 1.0}),
    "gamma": ("", {}),
}
_GAMMA = {"API": "API", "GAPI": "API", "CPS": "cps", "CPM": "cpm"}
_PLAUSIBLE = {
    "caliper": (25.0, 1000.0, "Caliper values look like inches, not mm. Check the unit in the source file."),
    "density": (0.8, 4.0, "Density values are outside 0.8-4.0 g/cc. Check the unit in the source file."),
}
# Longest first so bed_resolution_density is not taken for density.
_FAMILIES = sorted(_CANONICAL, key=len, reverse=True)


def _family(key: str) -> str | None:
    for family in _FAMILIES:
        if key == family or key.startswith(f"{family}_"):
            return family
    return None


def _metadata(value) -> dict:
    if value is None:
        return {}
    if isinstance(value, str):
        return json.loads(value)
    return dict(value)


def upgrade() -> None:
    bind = op.get_bind()
    curves = bind.execute(sa.text("SELECT id, key, unit, curve_metadata FROM curves")).fetchall()
    for curve_id, key, unit, raw_metadata in curves:
        family = _family(key or "")
        if family is None:
            continue
        metadata = _metadata(raw_metadata)
        if metadata.get("unit_normalised"):
            continue
        source = (unit or "").strip()
        cleaned = source.upper().replace(" ", "")
        if family == "gamma":
            target, factor = _GAMMA.get(cleaned, source), 1.0
        else:
            canonical_unit, factors = _CANONICAL[family]
            if cleaned not in factors:
                continue
            target, factor = canonical_unit, factors[cleaned]

        if factor != 1.0:
            bind.execute(
                sa.text("UPDATE curve_samples SET value = value * :factor WHERE curve_id = :curve_id"),
                {"factor": factor, "curve_id": curve_id},
            )

        warnings: list[str] = []
        if family in _PLAUSIBLE:
            low, high, message = _PLAUSIBLE[family]
            median = bind.execute(
                sa.text(
                    "SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY value) FROM curve_samples WHERE curve_id = :curve_id"
                ),
                {"curve_id": curve_id},
            ).scalar()
            if median is not None and (median < low or median > high):
                warnings.append(message)

        metadata.update(
            {
                "source_unit": metadata.get("source_unit") or source,
                "unit_conversion_factor": factor,
                "unit_normalised": True,
                "unit_warnings": warnings,
            }
        )
        bind.execute(
            sa.text("UPDATE curves SET unit = :unit, curve_metadata = CAST(:metadata AS json) WHERE id = :curve_id"),
            {"unit": target, "metadata": json.dumps(metadata), "curve_id": curve_id},
        )


def downgrade() -> None:
    bind = op.get_bind()
    curves = bind.execute(sa.text("SELECT id, curve_metadata FROM curves")).fetchall()
    for curve_id, raw_metadata in curves:
        metadata = _metadata(raw_metadata)
        if not metadata.get("unit_normalised"):
            continue
        factor = metadata.get("unit_conversion_factor") or 1.0
        if factor != 1.0:
            bind.execute(
                sa.text("UPDATE curve_samples SET value = value / :factor WHERE curve_id = :curve_id"),
                {"factor": factor, "curve_id": curve_id},
            )
        source_unit = metadata.get("source_unit") or ""
        for field in ("unit_normalised", "unit_conversion_factor", "unit_warnings"):
            metadata.pop(field, None)
        bind.execute(
            sa.text("UPDATE curves SET unit = :unit, curve_metadata = CAST(:metadata AS json) WHERE id = :curve_id"),
            {"unit": source_unit, "metadata": json.dumps(metadata), "curve_id": curve_id},
        )
