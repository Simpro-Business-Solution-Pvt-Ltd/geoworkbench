"""Keep correction audits when intervals are replaced; classify SPR as point resistance.

1. correction_audits.interval_id had a foreign key to lithology_intervals. Re-importing a borehole that
   had corrections ("Import borehole") deleted the old intervals and failed with a 500. An audit log
   must outlive the rows it describes, so the constraint is dropped and the id is kept as plain text.
2. SPR (single point resistance, ohm) was mapped to the resistivity family (ohm.m) and imported as
   `resistivity_spr`. Such curves are renamed to `point_resistance` with unit `ohm` when the borehole has
   no point_resistance curve yet.

Revision ID: 0019_audit_fk_and_spr_curves
Revises: 0018_normalise_curve_units
"""
import json

from alembic import op
import sqlalchemy as sa

revision = "0019_audit_fk_and_spr_curves"
down_revision = "0018_normalise_curve_units"
branch_labels = None
depends_on = None

FK_NAME = "correction_audits_interval_id_fkey"


def _metadata(value) -> dict:
    if value is None:
        return {}
    if isinstance(value, str):
        return json.loads(value)
    return dict(value)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for fk in inspector.get_foreign_keys("correction_audits"):
        if fk.get("referred_table") == "lithology_intervals" and fk.get("name"):
            op.drop_constraint(fk["name"], "correction_audits", type_="foreignkey")

    rows = bind.execute(
        sa.text("SELECT id, borehole_id, unit, label, curve_metadata FROM curves WHERE key = 'resistivity_spr'")
    ).fetchall()
    for curve_id, borehole_id, unit, label, raw_metadata in rows:
        taken = bind.execute(
            sa.text("SELECT 1 FROM curves WHERE borehole_id = :b AND key = 'point_resistance'"), {"b": borehole_id}
        ).first()
        if taken:
            continue
        metadata = _metadata(raw_metadata)
        metadata.update(
            {
                "canonical_key": "point_resistance",
                "curve_family": "point-resistance",
                "renamed_from": "resistivity_spr",
                "unit_warnings": [],
            }
        )
        bind.execute(
            sa.text(
                "UPDATE curves SET key = 'point_resistance', label = 'Point Resistance', unit = 'ohm', "
                "curve_metadata = CAST(:m AS json) WHERE id = :id"
            ),
            {"m": json.dumps(metadata), "id": curve_id},
        )


def downgrade() -> None:
    # The SPR rename is not reversed (it corrected a misclassification). Restoring the foreign key
    # would fail where audits reference replaced intervals, so it is only re-added when consistent.
    bind = op.get_bind()
    orphans = bind.execute(
        sa.text(
            "SELECT count(*) FROM correction_audits a LEFT JOIN lithology_intervals i ON i.id = a.interval_id "
            "WHERE i.id IS NULL"
        )
    ).scalar()
    if not orphans:
        op.create_foreign_key(FK_NAME, "correction_audits", "lithology_intervals", ["interval_id"], ["id"])
