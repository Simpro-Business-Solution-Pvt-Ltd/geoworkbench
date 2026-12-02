from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload
from pathlib import Path
import json
from copy import deepcopy

from app.db.models import (
    Borehole,
    BoreholeRevision,
    CoreImage,
    CorrectionAudit,
    Curve,
    CurveSample,
    DisplayLayout,
    LithologyInterval,
    Project,
    Site,
)
from app.domains.boreholes.schemas import (
    BoreholeCreate,
    BoreholeListItem,
    BoreholeStatusOut,
    BoreholeWorkbenchOut,
    CoreImageOut,
    CurveOut,
    DisplayLayoutPatch,
    CurveSampleWindowOut,
    CurveSampleOut,
    CorrectionAuditOut,
    DisplayLayoutOut,
    LithologyIntervalPatch,
    RevisionCompareFieldDiff,
    RevisionCompareIntervalDiff,
    RevisionCompareOut,
    RevisionOut,
)
from app.domains.display_layouts.defaults import default_borehole_layout
from app.services.las_import import display_curve_samples
from app.domains.quality.service import get_quality_settings_payload
from app.services.data_stage import GEOLOGIST_CORRECTED, merge_stage_metadata
from app.services.validation.borehole_validation import replace_validation_issues, validate_borehole


COREBOX_ROOT_NAME = "MTSE-65(PBH 62)"
FIELD_PHOTO_PREFIX = "field-photos/"


def corebox_asset_name(relative_path: str | None) -> str | None:
    if not relative_path:
        return None
    path = Path(relative_path.replace('\\', '/'))
    parts = path.parts
    if parts and parts[0] == COREBOX_ROOT_NAME:
        return "/".join(parts[1:])
    return "/".join(parts)


def corebox_asset_url(core_root: Path, asset_name: str | None) -> str | None:
    if not asset_name:
        return None
    asset_path = core_root / Path(asset_name)
    if not asset_path.exists():
        return None
    return f"/assets/corebox/{asset_name}?v={int(asset_path.stat().st_mtime)}"


def numeric_metadata_value(metadata: dict | None, key: str) -> float | None:
    if not metadata:
        return None
    value = metadata.get(key)
    return value if isinstance(value, (int, float)) else None


def borehole_coordinates(borehole: Borehole) -> dict | None:
    attributes = borehole.attributes if isinstance(borehole.attributes, dict) else {}
    collar = attributes.get("collar") if isinstance(attributes.get("collar"), dict) else {}
    pairs = [
        ("utm", "utm_easting", "utm_northing"),
        ("coalgrid", "coalgrid_easting", "coalgrid_northing"),
        ("collar", "collar_x", "collar_y"),
        ("geographic", "longitude", "latitude"),
    ]
    for system, x_key, y_key in pairs:
        x = numeric_metadata_value(collar, x_key)
        y = numeric_metadata_value(collar, y_key)
        if x is not None and y is not None:
            return {
                "system": system,
                "x": x,
                "y": y,
                "x_label": x_key,
                "y_label": y_key,
            }
    return None


def list_boreholes(db: Session) -> list[BoreholeListItem]:
    rows = db.execute(
        select(Borehole, Site, Project)
        .join(Site, Borehole.site_id == Site.id)
        .join(Project, Site.project_id == Project.id)
        .order_by(Project.code, Site.code, Borehole.code)
    ).all()
    return [
        BoreholeListItem(
            id=borehole.id,
            code=borehole.code,
            title=borehole.title,
            total_depth=borehole.total_depth,
            workflow_status=borehole.workflow_status,
            site_code=site.code,
            project_code=project.code,
            coordinates=borehole_coordinates(borehole),
        )
        for borehole, site, project in rows
    ]


def _get_or_create_site(db: Session, payload: BoreholeCreate) -> Site:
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


def create_borehole(db: Session, payload: BoreholeCreate) -> BoreholeListItem:
    existing = db.scalar(select(Borehole).where(Borehole.code == payload.borehole_code))
    if existing is not None:
        raise ValueError(f"Borehole code already exists: {payload.borehole_code}")

    site = _get_or_create_site(db, payload)
    borehole = Borehole(
        site=site,
        code=payload.borehole_code,
        title=payload.title or payload.borehole_code,
        state=payload.state,
        total_depth=max(0, payload.total_depth),
        closure_note="AWAITING DATA IMPORT",
        workflow_status=payload.workflow_status or "ready_for_data",
        attributes={
            "capture_source": "web",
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
        DisplayLayout(name="Central Review Display", mode="runtime", settings=default_borehole_layout())
    )
    db.add(borehole)
    db.commit()
    db.refresh(borehole)
    return BoreholeListItem(
        id=borehole.id,
        code=borehole.code,
        title=borehole.title,
        total_depth=borehole.total_depth,
        workflow_status=borehole.workflow_status,
        site_code=site.code,
        project_code=site.project.code,
        coordinates=borehole_coordinates(borehole),
    )


def _display_layout_options(borehole: Borehole) -> list[DisplayLayout]:
    return sorted(borehole.display_layouts, key=lambda item: item.id or 0)


def _select_display_layout(borehole: Borehole, display_layout_id: int | None = None) -> DisplayLayout | None:
    layouts = _display_layout_options(borehole)
    if display_layout_id is not None:
        return next((layout for layout in layouts if layout.id == display_layout_id), None)
    return layouts[0] if layouts else None


def get_workbench(
    db: Session, borehole_id: int, display_layout_id: int | None = None, *, sample_limit: int | None = None
) -> BoreholeWorkbenchOut:
    borehole = db.scalar(
        select(Borehole)
        .where(Borehole.id == borehole_id)
        .options(
            selectinload(Borehole.lithology_intervals),
            selectinload(Borehole.seam_intervals),
            selectinload(Borehole.core_images),
            selectinload(Borehole.display_layouts),
            selectinload(Borehole.validation_issues),
            selectinload(Borehole.ai_suggestions),
            selectinload(Borehole.source_imports),
            selectinload(Borehole.source_files),
            selectinload(Borehole.field_submissions),
            selectinload(Borehole.curves),
        )
    )
    if borehole is None:
        raise ValueError("Borehole not found")

    curves = []
    for curve in sorted(borehole.curves, key=lambda item: item.key):
        samples, display_metadata = (
            display_curve_samples(db, curve, max_samples=sample_limit) if sample_limit else display_curve_samples(db, curve)
        )
        curves.append(CurveOut(
            id=curve.id,
            key=curve.key,
            label=curve.label,
            unit=curve.unit,
            source_type=curve.source_type,
            color=curve.color,
            curve_metadata={**(curve.curve_metadata or {}), **display_metadata},
            samples=[
                CurveSampleOut(depth=sample.depth, value=sample.value)
                for sample in sorted(samples, key=lambda item: item.depth)
            ],
        ))

    core_root = Path(__file__).resolve().parents[4] / COREBOX_ROOT_NAME
    rock_lane_manifest_by_box: dict[int, dict] = {}
    for subdir in ("core-strips", "core-rock-lanes"):
        candidate = core_root / subdir / borehole.code / "manifest.json"
        if candidate.exists():
            manifest = json.loads(candidate.read_text(encoding="utf-8"))
            rock_lane_manifest_by_box = {
                int(box["box_number"]): box
                for box in manifest.get("boxes", [])
                if box.get("box_number") is not None
            }
            break

    images = []
    for image in sorted(borehole.core_images, key=lambda item: item.box_number):
        original_name = Path(image.file_path or image.name).name
        if image.name.startswith("demo-coal-block/"):
            original_name = image.name
        rock_lane_metadata = rock_lane_manifest_by_box.get(image.box_number)
        rock_lane_name = corebox_asset_name(
            rock_lane_metadata.get("strip_image") if rock_lane_metadata else None
        )
        rock_lane_preview_name = corebox_asset_name(
            rock_lane_metadata.get("preview_image") if rock_lane_metadata else None
        )
        rock_lane_url = corebox_asset_url(core_root, rock_lane_name)
        rock_lane_preview_url = corebox_asset_url(core_root, rock_lane_preview_name)
        strip_url = rock_lane_url
        strip_preview_url = rock_lane_preview_url if rock_lane_url else None
        strip_metadata = rock_lane_metadata
        from_depth = numeric_metadata_value(strip_metadata, "calibrated_from_depth")
        to_depth = numeric_metadata_value(strip_metadata, "calibrated_to_depth")
        effective_from = from_depth if from_depth is not None else image.from_depth
        effective_to = to_depth if to_depth is not None else image.to_depth
        depth_source = "entered" if (effective_from is not None and effective_to is not None) else "inferred"
        if (image.file_path or "").startswith(FIELD_PHOTO_PREFIX):
            # Photo uploaded from the field PWA or Import Center (see imports.service.link_photo_as_core_image).
            original_url = f"/assets/{image.file_path}"
        else:
            original_url = f"/assets/corebox/{original_name}"
        images.append(
            CoreImageOut(
                box_number=image.box_number,
                name=image.name,
                file_path=image.file_path,
                from_depth=effective_from,
                to_depth=effective_to,
                depth_source=depth_source,
                url=strip_preview_url or strip_url or original_url,
                original_url=original_url,
                strip_url=strip_url,
                strip_preview_url=strip_preview_url,
                strip_metadata=strip_metadata,
                image_metadata=image.image_metadata,
            )
        )

    layout_options = _display_layout_options(borehole)
    layout = _select_display_layout(borehole, display_layout_id)
    correction_audits = list(
        db.scalars(
            select(CorrectionAudit)
            .where(CorrectionAudit.borehole_id == borehole.id)
            .order_by(CorrectionAudit.changed_at.desc(), CorrectionAudit.id.desc())
        )
    )
    revisions = list(
        db.scalars(
            select(BoreholeRevision)
            .where(BoreholeRevision.borehole_id == borehole.id)
            .order_by(BoreholeRevision.revision_number)
        )
    )
    return BoreholeWorkbenchOut(
        id=borehole.id,
        code=borehole.code,
        title=borehole.title,
        state=borehole.state,
        total_depth=borehole.total_depth,
        closure_note=borehole.closure_note,
        source_workbook=borehole.source_workbook,
        source_sheet=borehole.source_sheet,
        workflow_status=borehole.workflow_status,
        attributes=borehole.attributes,
        lithology_intervals=sorted(borehole.lithology_intervals, key=lambda item: item.from_depth),
        seam_intervals=sorted(borehole.seam_intervals, key=lambda item: item.from_depth),
        curves=curves,
        core_images=images,
        layout=DisplayLayoutOut(
            id=layout.id,
            name=layout.name,
            mode=layout.mode,
            settings=layout.settings,
        )
        if layout
        else None,
        display_layouts=[
            DisplayLayoutOut(
                id=option.id,
                name=option.name,
                mode=option.mode,
                settings=option.settings,
            )
            for option in layout_options
        ],
        validation_issues=sorted(
            borehole.validation_issues,
            key=lambda item: (
                {"error": 0, "warning": 1, "info": 2}.get(item.severity, 3),
                item.from_depth if item.from_depth is not None else -1,
            ),
        ),
        ai_suggestions=sorted(
            borehole.ai_suggestions,
            key=lambda item: (
                {"open": 0, "accepted": 1, "rejected": 2}.get(item.status, 3),
                item.from_depth if item.from_depth is not None else -1,
                item.id,
            ),
        ),
        source_imports=sorted(borehole.source_imports, key=lambda item: item.id),
        field_submissions=sorted(borehole.field_submissions, key=lambda item: item.id),
        source_files=sorted(borehole.source_files, key=lambda item: item.id),
        correction_audits=[CorrectionAuditOut.model_validate(item) for item in correction_audits],
        revisions=[RevisionOut.model_validate(r) for r in revisions],
    )


def curve_sample_window(
    db: Session,
    borehole_id: int,
    curve_key: str,
    from_depth: float,
    to_depth: float,
    max_samples: int | None = None,
) -> CurveSampleWindowOut:
    window_from, window_to = sorted((float(from_depth), float(to_depth)))
    curve = db.scalar(
        select(Curve).where(Curve.borehole_id == borehole_id, Curve.key == curve_key)
    )
    if curve is None:
        raise ValueError("Curve not found")

    full_sample_count = int(
        db.scalar(
            select(func.count(CurveSample.id)).where(CurveSample.curve_id == curve.id)
        )
        or 0
    )
    visible_samples = list(
        db.scalars(
            select(CurveSample)
            .where(
                CurveSample.curve_id == curve.id,
                CurveSample.depth >= window_from,
                CurveSample.depth <= window_to,
            )
            .order_by(CurveSample.depth, CurveSample.id)
        )
    )
    before_sample = db.scalar(
        select(CurveSample)
        .where(CurveSample.curve_id == curve.id, CurveSample.depth < window_from)
        .order_by(CurveSample.depth.desc(), CurveSample.id.desc())
        .limit(1)
    )
    after_sample = db.scalar(
        select(CurveSample)
        .where(CurveSample.curve_id == curve.id, CurveSample.depth > window_to)
        .order_by(CurveSample.depth.asc(), CurveSample.id.asc())
        .limit(1)
    )

    samples_by_depth = {
        sample.depth: sample
        for sample in [before_sample, *visible_samples, after_sample]
        if sample is not None
    }
    boundary_samples = sorted(
        samples_by_depth.values(),
        key=lambda sample: (sample.depth, sample.id),
    )
    returned_samples = _decimate_curve_samples(boundary_samples, max_samples)
    display_mode = "window_decimated" if len(returned_samples) < len(boundary_samples) else "window_full"

    return CurveSampleWindowOut(
        borehole_id=borehole_id,
        curve_id=curve.id,
        key=curve.key,
        from_depth=window_from,
        to_depth=window_to,
        full_sample_count=full_sample_count,
        window_sample_count=len(visible_samples),
        returned_sample_count=len(returned_samples),
        display_mode=display_mode,
        samples=[
            CurveSampleOut(depth=sample.depth, value=sample.value)
            for sample in returned_samples
        ],
    )


def _decimate_curve_samples(samples: list[CurveSample], max_samples: int | None) -> list[CurveSample]:
    if max_samples is None or max_samples <= 0 or len(samples) <= max_samples:
        return samples
    if max_samples == 1:
        return [samples[0]]
    if max_samples == 2:
        return [samples[0], samples[-1]]

    interior_slots = max_samples - 2
    interior = samples[1:-1]
    if len(interior) <= interior_slots:
        return samples

    # Keep the minimum and maximum of each depth bucket so thin beds and spikes stay visible,
    # which plain striding would drop.
    buckets = interior_slots // 2
    if buckets >= 1:
        bucket_size = len(interior) / buckets
        selected = [samples[0]]
        for bucket in range(buckets):
            chunk = interior[int(bucket * bucket_size) : int((bucket + 1) * bucket_size)]
            if not chunk:
                continue
            low = min(chunk, key=lambda sample: sample.value)
            high = max(chunk, key=lambda sample: sample.value)
            if low is high:
                selected.append(low)
            else:
                selected.extend(sorted((low, high), key=lambda sample: (sample.depth, sample.id)))
        selected.append(samples[-1])
        return selected

    step = len(interior) / interior_slots
    selected = [samples[0]]
    selected.extend(
        interior[min(int(index * step), len(interior) - 1)]
        for index in range(interior_slots)
    )
    selected.append(samples[-1])
    return selected


def update_lithology_interval(
    db: Session, interval_id: str, patch: LithologyIntervalPatch, actor: str = "system"
) -> LithologyInterval:
    interval = db.get(LithologyInterval, interval_id)
    if interval is None:
        raise ValueError("Interval not found")

    change_reason = patch.change_reason
    evidence = _build_evidence_reference(patch)

    interval_fields = [
        "lithology_code",
        "lithology_label",
        "seam_name",
        "remark",
        "from_depth",
        "to_depth",
        "recovery",
        "recovery_percent",
        "rqd",
        "logged_color",
        "structural_features",
    ]
    updates = {k: v for k, v in patch.model_dump(exclude_unset=True).items() if k in interval_fields}
    before_values = {field: getattr(interval, field) for field in updates}
    before_attributes = dict(interval.attributes or {})
    for field, value in updates.items():
        setattr(interval, field, value)

    after_values = {field: getattr(interval, field) for field in updates}
    if before_values != after_values:
        interval.attributes = merge_stage_metadata(
            interval.attributes,
            GEOLOGIST_CORRECTED,
            source_type="manual_edit",
            actor=actor,
            note="Central geologist correction saved from workbench.",
        )
        db.add(
            CorrectionAudit(
                borehole_id=interval.borehole_id,
                interval_id=interval.id,
                changed_by=actor,
                change_reason=change_reason,
                evidence_reference=evidence,
                before_values={**before_values, "attributes": before_attributes},
                after_values={**after_values, "attributes": interval.attributes},
            )
        )
        db.flush()
        _create_revision(db, interval.borehole_id, actor, f"Correction to {interval.id}")
        _withdraw_export_approval(db, interval.borehole_id, actor, interval.id)
    db.add(interval)
    db.commit()
    db.refresh(interval)
    return interval


def _withdraw_export_approval(db: Session, borehole_id: int, actor: str, interval_id: str) -> None:
    """A correction after approval changes the approved data, so the borehole must be approved again."""
    borehole = db.get(Borehole, borehole_id)
    if borehole is None or borehole.workflow_status != "approved_for_export":
        return
    borehole.workflow_status = "central_corrected"
    db.add(
        CorrectionAudit(
            borehole_id=borehole.id,
            interval_id=interval_id,
            entity_type="borehole",
            changed_by=actor,
            change_reason="Export approval withdrawn: interval corrected after approval",
            before_values={"workflow_status": "approved_for_export"},
            after_values={"workflow_status": borehole.workflow_status},
        )
    )
    db.add(borehole)


def _build_evidence_reference(patch: LithologyIntervalPatch) -> dict | None:
    ref: dict = {}
    if patch.evidence_core_photo_id:
        ref["core_photo_id"] = patch.evidence_core_photo_id
    if patch.evidence_curve_key:
        ref["curve_key"] = patch.evidence_curve_key
    if patch.evidence_depth is not None:
        ref["depth"] = patch.evidence_depth
    return ref or None


def find_core_image_for_depth(db: Session, borehole_id: int, depth: float) -> CoreImage | None:
    return db.scalar(
        select(CoreImage)
        .where(CoreImage.borehole_id == borehole_id)
        .where(CoreImage.from_depth <= depth)
        .where(CoreImage.to_depth >= depth)
        .order_by(CoreImage.box_number)
    )


def update_display_layout(
    db: Session, layout_id: int, patch: DisplayLayoutPatch
) -> DisplayLayout:
    layout = db.get(DisplayLayout, layout_id)
    if layout is None:
        raise ValueError("Display layout not found")

    updates = patch.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if value is not None:
            setattr(layout, field, value)
    db.add(layout)
    db.commit()
    db.refresh(layout)
    return layout


def clone_display_layout(db: Session, layout_id: int, name: str | None = None) -> DisplayLayout:
    source = db.get(DisplayLayout, layout_id)
    if source is None:
        raise ValueError("Display layout not found")
    clone = DisplayLayout(
        borehole_id=source.borehole_id,
        name=name or f"{source.name} Copy",
        mode=source.mode,
        settings=deepcopy(source.settings),
    )
    db.add(clone)
    db.commit()
    db.refresh(clone)
    return clone


def delete_display_layout(db: Session, layout_id: int) -> DisplayLayout:
    layout = db.scalar(
        select(DisplayLayout)
        .where(DisplayLayout.id == layout_id)
        .options(selectinload(DisplayLayout.borehole).selectinload(Borehole.display_layouts))
    )
    if layout is None:
        raise ValueError("Display layout not found")
    borehole = layout.borehole
    remaining = [item for item in _display_layout_options(borehole) if item.id != layout.id]
    if not remaining:
        raise ValueError("At least one display layout must remain")
    fallback = remaining[0]
    db.delete(layout)
    db.commit()
    db.refresh(fallback)
    return fallback


def reset_borehole_display_layout(db: Session, borehole_id: int) -> DisplayLayout:
    borehole = db.scalar(
        select(Borehole)
        .where(Borehole.id == borehole_id)
        .options(selectinload(Borehole.display_layouts))
    )
    if borehole is None:
        raise ValueError("Borehole not found")
    layout = borehole.display_layouts[0] if borehole.display_layouts else None
    if layout is None:
        layout = DisplayLayout(borehole=borehole, name="Default Borehole Log", mode="runtime", settings={})
    layout.settings = default_borehole_layout()
    layout.mode = "runtime"
    db.add(layout)
    db.commit()
    db.refresh(layout)
    return layout


def approve_borehole_for_export(db: Session, borehole_id: int) -> BoreholeStatusOut:
    borehole = db.scalar(
        select(Borehole)
        .where(Borehole.id == borehole_id)
        .options(
            selectinload(Borehole.lithology_intervals),
            selectinload(Borehole.validation_issues),
            selectinload(Borehole.ai_suggestions),
            selectinload(Borehole.curves).selectinload(Curve.samples),
            selectinload(Borehole.core_images),
        )
    )
    if borehole is None:
        raise ValueError("Borehole not found")

    replace_validation_issues(borehole, validate_borehole(borehole, get_quality_settings_payload(db)))
    blocking_errors = [issue for issue in borehole.validation_issues if issue.severity == "error"]
    if blocking_errors:
        db.add(borehole)
        db.commit()
        return BoreholeStatusOut(
            id=borehole.id,
            code=borehole.code,
            workflow_status=borehole.workflow_status,
            message=f"Cannot approve: {len(blocking_errors)} validation error(s) remain.",
        )

    before_status = borehole.workflow_status
    borehole.workflow_status = "approved_for_export"
    db.add(
        CorrectionAudit(
            borehole_id=borehole.id,
            interval_id=borehole.lithology_intervals[0].id if borehole.lithology_intervals else "",
            entity_type="borehole",
            changed_by="central-geologist",
            change_reason="Approved borehole for export",
            before_values={"workflow_status": before_status},
            after_values={"workflow_status": borehole.workflow_status},
        )
    )
    db.add(borehole)
    db.commit()
    return BoreholeStatusOut(
        id=borehole.id,
        code=borehole.code,
        workflow_status=borehole.workflow_status,
        message="Borehole approved for export.",
    )


def _snapshot_intervals(db: Session, borehole_id: int) -> dict:
    intervals = list(
        db.scalars(
            select(LithologyInterval)
            .where(LithologyInterval.borehole_id == borehole_id)
            .order_by(LithologyInterval.from_depth)
        )
    )
    return {
        "intervals": [
            {
                "id": i.id,
                "from_depth": i.from_depth,
                "to_depth": i.to_depth,
                "lithology_code": i.lithology_code,
                "lithology_label": i.lithology_label,
                "display_color": i.display_color,
                "logged_color": i.logged_color,
                "seam_name": i.seam_name,
                "recovery": i.recovery,
                "recovery_percent": i.recovery_percent,
                "rqd": i.rqd,
                "structural_features": i.structural_features,
                "remark": i.remark,
                "image_box": i.image_box,
                "image_file": i.image_file,
                "attributes": i.attributes,
            }
            for i in intervals
        ]
    }


def _create_revision(db: Session, borehole_id: int, actor: str, change_reason: str | None) -> BoreholeRevision:
    max_rev = db.scalar(
        select(func.max(BoreholeRevision.revision_number)).where(BoreholeRevision.borehole_id == borehole_id)
    )
    next_number = (max_rev or 0) + 1
    snapshot = _snapshot_intervals(db, borehole_id)
    revision = BoreholeRevision(
        borehole_id=borehole_id,
        revision_number=next_number,
        created_by=actor,
        change_reason=change_reason,
        snapshot=snapshot,
    )
    db.add(revision)
    db.flush()
    return revision


def list_revisions(db: Session, borehole_id: int) -> list[RevisionOut]:
    borehole = db.get(Borehole, borehole_id)
    if borehole is None:
        raise ValueError("Borehole not found")
    revisions = list(
        db.scalars(
            select(BoreholeRevision)
            .where(BoreholeRevision.borehole_id == borehole_id)
            .order_by(BoreholeRevision.revision_number)
        )
    )
    return [RevisionOut.model_validate(r) for r in revisions]


def compare_revisions(db: Session, borehole_id: int, from_rev: int, to_rev: int) -> RevisionCompareOut:
    borehole = db.get(Borehole, borehole_id)
    if borehole is None:
        raise ValueError("Borehole not found")
    rev_from = db.scalar(
        select(BoreholeRevision).where(
            BoreholeRevision.borehole_id == borehole_id,
            BoreholeRevision.revision_number == from_rev,
        )
    )
    rev_to = db.scalar(
        select(BoreholeRevision).where(
            BoreholeRevision.borehole_id == borehole_id,
            BoreholeRevision.revision_number == to_rev,
        )
    )
    if rev_from is None:
        raise ValueError(f"Revision {from_rev} not found")
    if rev_to is None:
        raise ValueError(f"Revision {to_rev} not found")

    intervals_from = {i["id"]: i for i in rev_from.snapshot.get("intervals", [])}
    intervals_to = {i["id"]: i for i in rev_to.snapshot.get("intervals", [])}
    all_ids = set(intervals_from.keys()) | set(intervals_to.keys())

    changed_intervals: list[RevisionCompareIntervalDiff] = []
    total_changed = 0
    for interval_id in sorted(all_ids):
        before = intervals_from.get(interval_id, {})
        after = intervals_to.get(interval_id, {})
        ref = after or before
        field_diffs: list[RevisionCompareFieldDiff] = []
        fields = [
            "from_depth", "to_depth", "lithology_code", "lithology_label",
            "display_color", "logged_color", "seam_name", "recovery",
            "recovery_percent", "rqd", "structural_features", "remark",
            "image_box", "image_file",
        ]
        for field in fields:
            b_val = before.get(field)
            a_val = after.get(field)
            if b_val != a_val:
                field_diffs.append(RevisionCompareFieldDiff(interval_id=interval_id, field=field, before=b_val, after=a_val))
        if field_diffs:
            total_changed += len(field_diffs)
            changed_intervals.append(
                RevisionCompareIntervalDiff(
                    interval_id=interval_id,
                    interval_label=ref.get("lithology_label", interval_id),
                    from_depth=ref.get("from_depth", 0.0),
                    to_depth=ref.get("to_depth", 0.0),
                    fields=field_diffs,
                )
            )

    return RevisionCompareOut(
        from_revision=from_rev,
        to_revision=to_rev,
        changed_intervals=changed_intervals,
        total_changed_fields=total_changed,
    )


def restore_revision(
    db: Session, borehole_id: int, revision_number: int, actor: str, change_reason: str | None = None
) -> BoreholeRevision:
    borehole = db.get(Borehole, borehole_id)
    if borehole is None:
        raise ValueError("Borehole not found")
    target = db.scalar(
        select(BoreholeRevision).where(
            BoreholeRevision.borehole_id == borehole_id,
            BoreholeRevision.revision_number == revision_number,
        )
    )
    if target is None:
        raise ValueError(f"Revision {revision_number} not found")

    target_intervals = {i["id"]: i for i in target.snapshot.get("intervals", [])}
    current_intervals = list(
        db.scalars(
            select(LithologyInterval).where(LithologyInterval.borehole_id == borehole_id)
        )
    )
    current_by_id = {i.id: i for i in current_intervals}

    for interval_id, target_data in target_intervals.items():
        interval = current_by_id.get(interval_id)
        if interval is None:
            continue
        for field in [
            "from_depth", "to_depth", "lithology_code", "lithology_label",
            "display_color", "logged_color", "seam_name", "recovery",
            "recovery_percent", "rqd", "structural_features", "remark",
            "image_box", "image_file",
        ]:
            if field in target_data:
                setattr(interval, field, target_data[field])

    db.flush()
    reason = change_reason or f"Restore to revision {revision_number}"
    new_revision = _create_revision(db, borehole_id, actor, reason)
    db.commit()
    db.refresh(new_revision)
    return new_revision
