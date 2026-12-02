from copy import deepcopy
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    Borehole,
    Curve,
    CurveSample,
    DisplayLayout,
    FieldSubmission,
    LithologyInterval,
    Project,
    SeamInterval,
    Site,
    SourceImport,
)
from app.domains.boreholes.schemas import BoreholeListItem
from app.domains.display_layouts.defaults import default_borehole_layout
from app.domains.mobile.schemas import (
    MobileBoreholeCreate,
    MobileDemoCopyCreate,
    MobileFieldSubmissionCreate,
)
from app.services.data_stage import FIELD_SUBMITTED, merge_stage_metadata
from app.services.validation.borehole_validation import replace_validation_issues, validate_borehole


def _list_item(borehole: Borehole) -> BoreholeListItem:
    return BoreholeListItem(
        id=borehole.id,
        code=borehole.code,
        title=borehole.title,
        total_depth=borehole.total_depth,
        workflow_status=borehole.workflow_status,
        site_code=borehole.site.code,
        project_code=borehole.site.project.code,
    )


def _get_or_create_site(db: Session, payload: MobileBoreholeCreate) -> Site:
    project = db.scalar(select(Project).where(Project.code == payload.project_code))
    if project is None:
        project = Project(code=payload.project_code, name=payload.project_name)
        db.add(project)
        db.flush()
    site = db.scalar(
        select(Site).where(Site.project_id == project.id).where(Site.code == payload.site_code)
    )
    if site is None:
        site = Site(project=project, code=payload.site_code, name=payload.site_name or payload.site_code)
        db.add(site)
        db.flush()
    return site


def create_mobile_borehole(db: Session, payload: MobileBoreholeCreate) -> tuple[Borehole, bool]:
    """Returns (borehole, created). Re-creating an existing code returns the
    existing borehole without adding a second draft submission."""
    existing = db.scalar(select(Borehole).where(Borehole.code == payload.borehole_code))
    if existing is not None:
        return existing, False
    site = _get_or_create_site(db, payload)
    # Total depth is the planned/total depth entered in the form. It used to be replaced by the
    # current (drilled) depth, which lost the planned value; the current depth is kept separately.
    total_depth = max(payload.total_depth or 0, payload.current_depth or 0)
    borehole = Borehole(
        site=site,
        code=payload.borehole_code,
        title=payload.title or f"{payload.borehole_code} field capture",
        state=payload.state,
        total_depth=total_depth,
        closure_note="FIELD LOGGING IN PROGRESS",
        workflow_status="logging_in_progress",
        attributes={
            "capture_source": "mobile",
            "block": payload.site_code,
            "current_depth": payload.current_depth,
            "collar": {
                "coalgrid_easting": payload.coalgrid_easting,
                "coalgrid_northing": payload.coalgrid_northing,
                "utm_easting": payload.utm_easting,
                "utm_northing": payload.utm_northing,
                "reduced_level": payload.reduced_level,
                "water_level": payload.water_level,
                "coordinate_system": payload.coordinate_system,
            },
        },
    )
    borehole.display_layouts.append(
        DisplayLayout(name="Mobile Field Review", mode="runtime", settings=default_borehole_layout())
    )
    borehole.field_submissions.append(
        FieldSubmission(
            submission_type="mobile_borehole_create",
            status="synced",
            submitted_by="mobile-app",
            payload=payload.model_dump(mode="json"),
        )
    )
    db.add(borehole)
    db.commit()
    db.refresh(borehole)
    return borehole, True


def find_submission_by_client_id(
    db: Session, borehole_id: int, client_submission_id: str
) -> FieldSubmission | None:
    return db.scalar(
        select(FieldSubmission).where(
            FieldSubmission.borehole_id == borehole_id,
            FieldSubmission.client_submission_id == client_submission_id,
        )
    )


def submit_field_data(db: Session, payload: MobileFieldSubmissionCreate) -> tuple[FieldSubmission, bool]:
    """Returns (submission, replayed). A replay re-sends the same outbox item after an
    interrupted or lost response; it returns the original submission without
    duplicating intervals or seam records."""
    borehole = db.scalar(
        select(Borehole)
        .where(Borehole.id == payload.borehole_id)
        .options(
            selectinload(Borehole.lithology_intervals),
            selectinload(Borehole.seam_intervals),
            selectinload(Borehole.validation_issues),
        )
    )
    if borehole is None:
        raise ValueError("Borehole not found")
    if payload.client_submission_id:
        existing = find_submission_by_client_id(db, payload.borehole_id, payload.client_submission_id)
        if existing is not None:
            return existing, True
    if payload.current_depth is not None:
        borehole.total_depth = max(borehole.total_depth, payload.current_depth)
        borehole.workflow_status = "field_submitted"

    submission = FieldSubmission(
        borehole=borehole,
        submission_type=payload.submission_type,
        status=payload.status,
        submitted_by=payload.submitted_by,
        payload=payload.model_dump(mode="json"),
        client_submission_id=payload.client_submission_id,
        device_captured_at=payload.device_captured_at,
        device_timezone=payload.device_timezone,
    )
    borehole.field_submissions.append(submission)

    # Runtime parameters (water level, drilling status, ...) are kept on each interval they were
    # captured with, so the web workbench can show them. Before, they only lived in the raw payload.
    runtime_parameters = [
        parameter.model_dump(mode="json")
        for parameter in payload.runtime_parameters
        if str(parameter.name).strip() and str(parameter.value).strip()
    ]
    if payload.apply_to_log and payload.lithology_intervals:
        start_index = len(borehole.lithology_intervals) + 1
        for index, item in enumerate(payload.lithology_intervals, start=start_index):
            borehole.lithology_intervals.append(
                LithologyInterval(
                    # The suffix keeps ids unique when two submissions arrive at the same moment;
                    # a count-only id made the second one fail with a duplicate-key error (500).
                    id=f"{borehole.code.lower()}-mobile-lith-{index}-{uuid4().hex[:6]}",
                    source_row=None,
                    from_depth=item.from_depth,
                    to_depth=item.to_depth,
                    lithology_code=item.lithology_code,
                    lithology_label=item.lithology_label or item.lithology_code or "Unknown",
                    display_color="#8aa29e",
                    logged_color=item.logged_color,
                    seam_name=item.seam_name,
                    recovery=item.recovery,
                    recovery_percent=item.recovery_percent,
                    rqd=item.rqd,
                    structural_features=item.structural_features,
                    remark=item.remark,
                    attributes=merge_stage_metadata(
                        {"runtime_parameters": runtime_parameters} if runtime_parameters else {},
                        FIELD_SUBMITTED,
                        source_type="mobile_interval_form",
                        source_name=payload.submission_type,
                        actor=payload.submitted_by,
                    ),
                )
            )
            # A seam named in the field becomes a seam record too, so it shows on the Seam
            # track, in Correlation and in coal thickness (the Excel import does the same).
            if item.seam_name and item.seam_name.strip() and item.to_depth > item.from_depth:
                borehole.seam_intervals.append(
                    SeamInterval(
                        id=f"{borehole.code.lower()}-mobile-seam-{index}-{uuid4().hex[:6]}",
                        source_row=None,
                        name=item.seam_name.strip(),
                        from_depth=item.from_depth,
                        to_depth=item.to_depth,
                        thickness=round(item.to_depth - item.from_depth, 3),
                        lithology_code=item.lithology_code,
                        lithology_label=item.lithology_label or item.lithology_code,
                        attributes=merge_stage_metadata(
                            {},
                            FIELD_SUBMITTED,
                            source_type="mobile_interval_form",
                            source_name=payload.submission_type,
                            actor=payload.submitted_by,
                        ),
                    )
                )
    replace_validation_issues(borehole, validate_borehole(borehole))
    db.add(borehole)
    try:
        db.commit()
    except IntegrityError:
        # A concurrent request with the same client_submission_id committed first.
        db.rollback()
        existing = (
            find_submission_by_client_id(db, payload.borehole_id, payload.client_submission_id)
            if payload.client_submission_id
            else None
        )
        if existing is None:
            raise
        return existing, True
    db.refresh(submission)
    return submission, False


def create_demo_copy(db: Session, payload: MobileDemoCopyCreate) -> tuple[Borehole, bool]:
    """Returns (borehole, created). Re-copying an existing code returns the
    existing borehole without duplicating intervals, seams, or curves."""
    existing = db.scalar(select(Borehole).where(Borehole.code == payload.new_code))
    if existing is not None:
        return existing, False
    source = db.scalar(
        select(Borehole)
        .where(Borehole.id == payload.source_borehole_id)
        .options(
            selectinload(Borehole.site).selectinload(Site.project),
            selectinload(Borehole.lithology_intervals),
            selectinload(Borehole.seam_intervals),
            selectinload(Borehole.curves).selectinload(Curve.samples),
            selectinload(Borehole.core_images),
        )
    )
    if source is None:
        raise ValueError("Source borehole not found")

    borehole = Borehole(
        site=source.site,
        code=payload.new_code,
        title=f"{source.title} {payload.title_suffix}".strip(),
        state=source.state,
        total_depth=source.total_depth,
        closure_note="MOBILE DEMO COPY - FIELD SUBMITTED",
        source_workbook=source.source_workbook,
        source_sheet=source.source_sheet,
        workflow_status="field_submitted",
    )
    for item in source.lithology_intervals:
        borehole.lithology_intervals.append(
            LithologyInterval(
                id=f"{payload.new_code.lower()}-{item.id}",
                source_row=item.source_row,
                from_depth=item.from_depth,
                to_depth=item.to_depth,
                lithology_code=item.lithology_code,
                lithology_label=item.lithology_label,
                display_color=item.display_color,
                logged_color=item.logged_color,
                seam_name=item.seam_name,
                recovery=item.recovery,
                recovery_percent=item.recovery_percent,
                rqd=item.rqd,
                structural_features=item.structural_features,
                remark=item.remark,
                image_box=item.image_box,
                image_file=item.image_file,
                attributes=merge_stage_metadata(
                    item.attributes,
                    FIELD_SUBMITTED,
                    source_type="mobile_demo_copy",
                    source_name=source.code,
                    actor=payload.submitted_by,
                    note="Copied from an existing borehole for field submission demonstration.",
                ),
            )
        )
    for item in source.seam_intervals:
        borehole.seam_intervals.append(
            SeamInterval(
                id=f"{payload.new_code.lower()}-{item.id}",
                source_row=item.source_row,
                name=item.name,
                from_depth=item.from_depth,
                to_depth=item.to_depth,
                thickness=item.thickness,
                lithology_code=item.lithology_code,
                lithology_label=item.lithology_label,
                image_box=item.image_box,
                attributes=merge_stage_metadata(
                    item.attributes,
                    FIELD_SUBMITTED,
                    source_type="mobile_demo_copy",
                    source_name=source.code,
                    actor=payload.submitted_by,
                    note="Copied from an existing borehole for field submission demonstration.",
                ),
            )
        )
    for curve in source.curves:
        next_curve = Curve(
            key=curve.key,
            label=curve.label,
            unit=curve.unit,
            source_type="mobile_demo_copy",
            color=curve.color,
            curve_metadata=merge_stage_metadata(
                curve.curve_metadata,
                FIELD_SUBMITTED,
                source_type="mobile_demo_copy",
                source_name=source.code,
                actor=payload.submitted_by,
                note="Copied from an existing borehole for field submission demonstration.",
            ),
        )
        next_curve.samples = [
            CurveSample(depth=sample.depth, value=sample.value) for sample in curve.samples
        ]
        borehole.curves.append(next_curve)

    borehole.display_layouts.append(
        DisplayLayout(
            name="Mobile Submitted Review",
            mode="runtime",
            settings=deepcopy(default_borehole_layout()),
        )
    )
    borehole.source_imports.append(
        SourceImport(
            import_type="mobile_demo_copy",
            source_name=source.code,
            status="field_submitted",
            summary={"source_borehole_id": source.id, "source_code": source.code},
        )
    )
    borehole.field_submissions.append(
        FieldSubmission(
            submission_type="mobile_demo_copy",
            status="synced",
            submitted_by=payload.submitted_by,
            payload=payload.model_dump(mode="json"),
        )
    )
    db.add(borehole)
    db.flush()
    replace_validation_issues(borehole, validate_borehole(borehole))
    db.commit()
    db.refresh(borehole)
    return borehole, True
