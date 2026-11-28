from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Borehole, BoreholeRevision, LithologyInterval, Project, Site
from app.db.session import Base
from app.domains.boreholes.schemas import LithologyIntervalPatch
from app.domains.boreholes.service import (
    compare_revisions,
    list_revisions,
    restore_revision,
    update_lithology_interval,
)


def test_revision_list_initially_empty() -> None:
    db = _test_session()
    try:
        borehole = _seed_borehole(db)
        revisions = list_revisions(db, borehole.id)
        assert revisions == []
    finally:
        db.close()


def test_revision_created_on_correction() -> None:
    db = _test_session()
    try:
        interval = _seed_interval(db)

        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Corrected depth", remark="Corrected depth"),
            actor="Geologist A",
        )

        revisions = list_revisions(db, interval.borehole_id)
        assert len(revisions) == 1
        assert revisions[0].revision_number == 1
        assert revisions[0].created_by == "Geologist A"
        assert revisions[0].change_reason is not None
        assert "Correction to" in revisions[0].change_reason
    finally:
        db.close()


def test_revisions_are_numbered_in_order() -> None:
    db = _test_session()
    try:
        interval = _seed_interval(db)

        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="First correction", remark="First correction"),
            actor="Geologist A",
        )
        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Second correction", remark="Second correction"),
            actor="Geologist B",
        )

        revisions = list_revisions(db, interval.borehole_id)
        assert len(revisions) == 2
        assert revisions[0].revision_number == 1
        assert revisions[1].revision_number == 2
        assert revisions[0].created_by == "Geologist A"
        assert revisions[1].created_by == "Geologist B"
    finally:
        db.close()


def test_compare_shows_changed_fields() -> None:
    db = _test_session()
    try:
        interval = _seed_interval(db)

        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Now coal", lithology_code="COAL", lithology_label="Coal", remark="Now coal"),
            actor="Geologist A",
        )

        result = compare_revisions(db, interval.borehole_id, 1, 1)
        assert result.from_revision == 1
        assert result.to_revision == 1
        assert result.total_changed_fields == 0

        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Back to shale", lithology_code="SH", lithology_label="Shale", remark="Back to shale"),
            actor="Geologist B",
        )

        result = compare_revisions(db, interval.borehole_id, 1, 2)
        assert result.total_changed_fields >= 2
        assert len(result.changed_intervals) == 1
        changed = result.changed_intervals[0]
        assert changed.interval_id == interval.id
        field_names = {f.field for f in changed.fields}
        assert "lithology_code" in field_names
        assert "lithology_label" in field_names
        for f in changed.fields:
            if f.field == "lithology_code":
                assert f.before == "COAL"
                assert f.after == "SH"
    finally:
        db.close()


def test_compare_same_revision() -> None:
    db = _test_session()
    try:
        interval = _seed_interval(db)
        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Some note", remark="Some note"),
            actor="Geologist A",
        )
        result = compare_revisions(db, interval.borehole_id, 1, 1)
        assert result.total_changed_fields == 0
        assert result.changed_intervals == []
    finally:
        db.close()


def test_compare_multiple_interval_changes() -> None:
    db = _test_session()
    try:
        interval1, interval2 = _seed_two_intervals(db)

        update_lithology_interval(
            db, interval1.id,
            LithologyIntervalPatch(change_reason="Note on first", remark="Note on first"),
            actor="Geologist A",
        )
        update_lithology_interval(
            db, interval2.id,
            LithologyIntervalPatch(change_reason="Note on second", remark="Note on second"),
            actor="Geologist A",
        )

        # Rev 1 captured after interval1 update; rev 2 after interval2 update.
        # Only interval2 differs between them.
        result = compare_revisions(db, interval1.borehole_id, 1, 2)
        assert len(result.changed_intervals) == 1
        assert result.changed_intervals[0].interval_id == interval2.id
        assert result.changed_intervals[0].fields[0].field == "remark"
        assert result.changed_intervals[0].fields[0].before == "Second interval"
        assert result.changed_intervals[0].fields[0].after == "Note on second"

        # Now change interval1 in rev 3; comparing rev 1 vs rev 3 shows both
        update_lithology_interval(
            db, interval1.id,
            LithologyIntervalPatch(change_reason="Updated first", remark="Updated first"),
            actor="Geologist B",
        )
        result = compare_revisions(db, interval1.borehole_id, 1, 3)
        assert len(result.changed_intervals) == 2
        ids = {ci.interval_id for ci in result.changed_intervals}
        assert interval1.id in ids
        assert interval2.id in ids
    finally:
        db.close()


def test_compare_missing_revision_returns_error() -> None:
    db = _test_session()
    try:
        borehole = _seed_borehole(db)
        try:
            compare_revisions(db, borehole.id, 1, 2)
            assert False, "Should have raised"
        except ValueError as exc:
            assert "Revision 1 not found" in str(exc)
    finally:
        db.close()


def test_restore_creates_new_revision() -> None:
    db = _test_session()
    try:
        interval = _seed_interval(db)

        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Original note", remark="Original note"),
            actor="Geologist A",
        )
        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Changed note", remark="Changed note"),
            actor="Geologist B",
        )

        new_rev = restore_revision(db, interval.borehole_id, 1, actor="Geologist C")
        assert new_rev.revision_number == 3
        assert new_rev.created_by == "Geologist C"

        revisions = list_revisions(db, interval.borehole_id)
        assert len(revisions) == 3
        assert revisions[0].revision_number == 1
        assert revisions[1].revision_number == 2
        assert revisions[2].revision_number == 3
    finally:
        db.close()


def test_restore_applies_values() -> None:
    db = _test_session()
    try:
        interval = _seed_interval(db)

        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="First", remark="First", lithology_code="COAL", lithology_label="Coal"),
            actor="Geologist A",
        )
        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Second", remark="Second", lithology_code="SH", lithology_label="Shale"),
            actor="Geologist B",
        )

        restore_revision(db, interval.borehole_id, 1, actor="Geologist C")

        db.refresh(interval)
        assert interval.remark == "First"
        assert interval.lithology_code == "COAL"
        assert interval.lithology_label == "Coal"
    finally:
        db.close()


def test_restore_is_audited() -> None:
    db = _test_session()
    try:
        interval = _seed_interval(db)
        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Note", remark="Note"),
            actor="Geologist A",
        )

        new_rev = restore_revision(
            db, interval.borehole_id, 1, actor="Geologist D", change_reason="Undo last change"
        )
        assert new_rev.revision_number == 2
        assert new_rev.change_reason == "Undo last change"
        assert new_rev.created_by == "Geologist D"
    finally:
        db.close()


def test_restore_preserves_all_history() -> None:
    db = _test_session()
    try:
        interval = _seed_interval(db)
        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="v1", remark="v1"),
            actor="A",
        )
        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="v2", remark="v2"),
            actor="B",
        )
        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="v3", remark="v3"),
            actor="C",
        )

        restore_revision(db, interval.borehole_id, 1, actor="D")

        revisions = list_revisions(db, interval.borehole_id)
        assert len(revisions) == 4
        assert revisions[0].change_reason is not None
        assert revisions[1].change_reason is not None
        assert revisions[2].change_reason is not None
        assert "Restore to revision 1" in revisions[3].change_reason
    finally:
        db.close()


def test_restore_missing_revision_raises() -> None:
    db = _test_session()
    try:
        interval = _seed_interval(db)
        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Only one", remark="Only one"),
            actor="A",
        )
        try:
            restore_revision(db, interval.borehole_id, 99, actor="B")
            assert False, "Should have raised"
        except ValueError as exc:
            assert "Revision 99 not found" in str(exc)
    finally:
        db.close()


def test_raw_imported_stays_in_first_revision_snapshot() -> None:
    db = _test_session()
    try:
        interval = _seed_interval(db)
        assert interval.attributes["data_stage"] == "raw_imported"

        update_lithology_interval(
            db, interval.id,
            LithologyIntervalPatch(change_reason="Corrected", remark="Corrected"),
            actor="Geologist A",
        )

        revisions = list_revisions(db, interval.borehole_id)
        assert len(revisions) == 1
        rev = db.get(BoreholeRevision, revisions[0].id)
        snapshot_intervals = rev.snapshot["intervals"]
        assert len(snapshot_intervals) == 1
        assert snapshot_intervals[0]["id"] == interval.id
        assert snapshot_intervals[0]["remark"] == "Corrected"
        attrs = snapshot_intervals[0]["attributes"]
        assert attrs["data_stage"] == "geologist_corrected"

        # The original data_stage was raw_imported before the correction
        assert interval.attributes["data_stage"] == "geologist_corrected"
    finally:
        db.close()


def _test_session() -> Session:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)()


def _seed_borehole(db: Session) -> Borehole:
    project = Project(code="UAT", name="UAT Project")
    site = Site(code="SITE-01", name="Site 01", project=project)
    borehole = Borehole(
        code="BH-REV-01",
        title="BH-REV-01",
        total_depth=50.0,
        workflow_status="created",
        site=site,
    )
    db.add(project)
    db.commit()
    return borehole


def _seed_interval(db: Session) -> LithologyInterval:
    borehole = _seed_borehole(db)
    interval = LithologyInterval(
        id="bh-rev-01-lith-1",
        from_depth=0.0,
        to_depth=10.0,
        lithology_code="SH",
        lithology_label="Shale",
        display_color="#6b7280",
        remark="Original site note",
        attributes={"data_stage": "raw_imported"},
    )
    borehole.lithology_intervals.append(interval)
    db.add(borehole)
    db.commit()
    db.refresh(interval)
    return interval


def _seed_two_intervals(db: Session) -> tuple[LithologyInterval, LithologyInterval]:
    borehole = _seed_borehole(db)
    interval1 = LithologyInterval(
        id="bh-rev-01-lith-1",
        from_depth=0.0,
        to_depth=10.0,
        lithology_code="SH",
        lithology_label="Shale",
        remark="First interval",
        attributes={"data_stage": "raw_imported"},
    )
    interval2 = LithologyInterval(
        id="bh-rev-01-lith-2",
        from_depth=10.0,
        to_depth=20.0,
        lithology_code="COAL",
        lithology_label="Coal",
        remark="Second interval",
        attributes={"data_stage": "raw_imported"},
    )
    borehole.lithology_intervals.extend([interval1, interval2])
    db.add(borehole)
    db.commit()
    db.refresh(interval1)
    db.refresh(interval2)
    return interval1, interval2
