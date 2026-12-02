from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.models import Borehole, LithologyInterval, Project, Site
from app.db.session import Base
from app.domains.boreholes.schemas import LithologyIntervalPatch
from app.domains.boreholes.service import update_lithology_interval
from app.domains.exports.service import create_export, export_readiness


@pytest.fixture()
def export_dirs(tmp_path: Path):
    settings = get_settings()
    original = (settings.repo_root, settings.export_root)
    settings.repo_root = tmp_path
    settings.export_root = tmp_path / "exports"
    yield tmp_path
    settings.repo_root, settings.export_root = original


def test_approved_final_export_is_refused_for_an_unapproved_borehole(export_dirs: Path) -> None:
    db = _test_session()
    try:
        borehole = _seed_borehole(db, workflow_status="imported_with_excel_merge")

        with pytest.raises(ValueError, match="not approved for export"):
            create_export(db, borehole.id, "corrected_lithology_csv", export_settings={"stage": "approved_final"})

        # Draft stages stay available.
        job = create_export(db, borehole.id, "corrected_lithology_csv", export_settings={"stage": "central_corrected"})
        assert job.status == "generated"
    finally:
        db.close()


def test_approved_final_export_is_allowed_once_approved(export_dirs: Path) -> None:
    db = _test_session()
    try:
        borehole = _seed_borehole(db, workflow_status="approved_for_export")

        job = create_export(db, borehole.id, "corrected_lithology_csv", export_settings={"stage": "approved_final"})

        assert job.status == "generated"
        checks = {check["key"]: check for check in export_readiness(db, borehole.id)["checks"]}
        assert checks["export_approval"]["status"] == "pass"
    finally:
        db.close()


def test_editing_an_interval_withdraws_export_approval(export_dirs: Path) -> None:
    db = _test_session()
    try:
        borehole = _seed_borehole(db, workflow_status="approved_for_export")

        update_lithology_interval(
            db,
            "bh-appr-01-lith-1",
            LithologyIntervalPatch(change_reason="Late correction", remark="changed after approval"),
            actor="Central Geologist",
        )

        db.refresh(borehole)
        assert borehole.workflow_status == "central_corrected"
        with pytest.raises(ValueError, match="not approved for export"):
            create_export(db, borehole.id, "corrected_lithology_csv", export_settings={"stage": "approved_final"})
    finally:
        db.close()


def _test_session() -> Session:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)()


def _seed_borehole(db: Session, *, workflow_status: str) -> Borehole:
    project = Project(code="UAT", name="UAT Project")
    borehole = Borehole(
        code="BH-APPR-01",
        title="BH-APPR-01",
        total_depth=10,
        workflow_status=workflow_status,
        site=Site(code="SITE-01", name="Site 01", project=project),
    )
    borehole.lithology_intervals.append(
        LithologyInterval(
            id="bh-appr-01-lith-1",
            from_depth=0.0,
            to_depth=1.0,
            lithology_code="SH",
            lithology_label="Shale",
            display_color="#6b7280",
            remark="Original",
            attributes={"data_stage": "raw_imported"},
        )
    )
    db.add(project)
    db.commit()
    db.refresh(borehole)
    return borehole
