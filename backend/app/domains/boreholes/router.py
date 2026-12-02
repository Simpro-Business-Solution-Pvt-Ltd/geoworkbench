from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.core.cache import get_cache_store, invalidate_for_event
from app.core.config import get_settings
from app.core.realtime import publish_workbench_event
from app.db.session import get_db
from app.domains.auth.router import current_user, require_permission
from app.domains.boreholes import service
from app.domains.boreholes.schemas import (
    BoreholeCreate,
    BoreholeListItem,
    BoreholeStatusOut,
    BoreholeWorkbenchOut,
    CurveSampleWindowOut,
    DisplayLayoutCloneRequest,
    DisplayLayoutOut,
    DisplayLayoutPatch,
    LithologyIntervalOut,
    LithologyIntervalPatch,
    RevisionCompareOut,
    RevisionOut,
    RevisionRestoreRequest,
)

router = APIRouter()
settings = get_settings()


@router.get("", response_model=list[BoreholeListItem])
def list_boreholes(
    response: Response,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> list[BoreholeListItem]:
    cache = get_cache_store()
    version = cache.get_version("borehole-list")
    key = cache.key("borehole-list", cache.access_scope(authorization), version)
    lookup = cache.get_json_text(key)
    if lookup.value is not None:
        return Response(
            content=lookup.value,
            media_type="application/json",
            headers={"X-GeoWorkbench-Cache": "HIT"},
        )
    result = service.list_boreholes(db)
    cache.set_json(
        key,
        [item.model_dump(mode="json") for item in result],
        settings.cache_borehole_list_ttl_seconds,
    )
    response.headers["X-GeoWorkbench-Cache"] = lookup.status
    return result


@router.post("", dependencies=[Depends(require_permission("workspace.edit", "import.manage"))], response_model=BoreholeListItem)
def create_borehole(
    payload: BoreholeCreate,
    db: Session = Depends(get_db),
    user=Depends(current_user),
) -> BoreholeListItem:
    try:
        result = service.create_borehole(db, payload)
        invalidate_for_event("workbench.borehole.created", result.id, "borehole")
        publish_workbench_event(
            "workbench.borehole.created",
            borehole_id=result.id,
            entity="borehole",
            operation="created",
            payload={"code": result.code, "actor": user.display_name or user.username},
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{borehole_id}/workbench", response_model=BoreholeWorkbenchOut)
def get_workbench(
    borehole_id: int,
    response: Response,
    display_layout_id: int | None = None,
    sample_limit: int | None = Query(default=None, ge=50, le=6000),
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> BoreholeWorkbenchOut:
    # sample_limit lets overview screens (Correlation) ask for a light payload; the workbench
    # itself keeps the default of up to 6000 display samples per curve.
    cache = get_cache_store()
    version = cache.get_version(f"borehole:{borehole_id}:data")
    key = cache.key(
        "workbench",
        cache.access_scope(authorization),
        borehole_id,
        display_layout_id or "default",
        sample_limit or "full",
        version,
    )
    lookup = cache.get_json_text(key)
    if lookup.value is not None:
        return Response(
            content=lookup.value,
            media_type="application/json",
            headers={"X-GeoWorkbench-Cache": "HIT"},
        )
    try:
        result = service.get_workbench(db, borehole_id, display_layout_id, sample_limit=sample_limit)
        cache.set_json(key, result.model_dump(mode="json"), settings.cache_workbench_ttl_seconds)
        response.headers["X-GeoWorkbench-Cache"] = lookup.status
        return result
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{borehole_id}/curves/{curve_key}/samples", response_model=CurveSampleWindowOut)
def get_curve_sample_window(
    borehole_id: int,
    curve_key: str,
    response: Response,
    from_depth: float,
    to_depth: float,
    max_samples: int | None = None,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> CurveSampleWindowOut:
    cache = get_cache_store()
    version = cache.get_version(f"borehole:{borehole_id}:curves")
    window_from, window_to = sorted((round(float(from_depth), 3), round(float(to_depth), 3)))
    key = cache.key(
        "curve-window",
        cache.access_scope(authorization),
        borehole_id,
        curve_key,
        f"{window_from:.3f}",
        f"{window_to:.3f}",
        max_samples if max_samples is not None else "all",
        version,
    )
    lookup = cache.get_json_text(key)
    if lookup.value is not None:
        return Response(
            content=lookup.value,
            media_type="application/json",
            headers={"X-GeoWorkbench-Cache": "HIT"},
        )
    try:
        result = service.curve_sample_window(
            db,
            borehole_id,
            curve_key,
            from_depth,
            to_depth,
            max_samples,
        )
        cache.set_json(key, result.model_dump(mode="json"), settings.cache_curve_window_ttl_seconds)
        response.headers["X-GeoWorkbench-Cache"] = lookup.status
        return result
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/intervals/{interval_id}", dependencies=[Depends(require_permission("workspace.edit"))], response_model=LithologyIntervalOut)
def patch_interval(
    interval_id: str,
    patch: LithologyIntervalPatch,
    db: Session = Depends(get_db),
    user=Depends(current_user),
) -> LithologyIntervalOut:
    try:
        actor = user.display_name or user.username
        interval = service.update_lithology_interval(db, interval_id, patch, actor=actor)
        publish_workbench_event(
            "workbench.interval.updated",
            borehole_id=interval.borehole_id,
            entity="lithology_interval",
            operation="updated",
            payload={"interval_id": interval.id, "actor": actor},
        )
        return interval
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/display-layouts/{layout_id}", dependencies=[Depends(require_permission("workspace.edit"))], response_model=DisplayLayoutOut)
def patch_display_layout(
    layout_id: int, patch: DisplayLayoutPatch, db: Session = Depends(get_db)
) -> DisplayLayoutOut:
    try:
        layout = service.update_display_layout(db, layout_id, patch)
        publish_workbench_event(
            "workbench.layout.updated",
            borehole_id=layout.borehole_id,
            entity="display_layout",
            operation="updated",
            payload={"layout_id": layout.id},
        )
        return layout
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/display-layouts/{layout_id}/clone", dependencies=[Depends(require_permission("workspace.edit"))], response_model=DisplayLayoutOut)
def clone_display_layout(
    layout_id: int,
    payload: DisplayLayoutCloneRequest | None = None,
    db: Session = Depends(get_db),
) -> DisplayLayoutOut:
    try:
        layout = service.clone_display_layout(db, layout_id, payload.name if payload else None)
        publish_workbench_event(
            "workbench.layout.created",
            borehole_id=layout.borehole_id,
            entity="display_layout",
            operation="created",
            payload={"layout_id": layout.id},
        )
        return layout
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/display-layouts/{layout_id}", dependencies=[Depends(require_permission("workspace.edit"))], response_model=DisplayLayoutOut)
def delete_display_layout(layout_id: int, db: Session = Depends(get_db)) -> DisplayLayoutOut:
    try:
        layout = service.delete_display_layout(db, layout_id)
        publish_workbench_event(
            "workbench.layout.deleted",
            borehole_id=layout.borehole_id,
            entity="display_layout",
            operation="deleted",
            payload={"layout_id": layout.id},
        )
        return layout
    except ValueError as exc:
        status_code = 400 if "must remain" in str(exc) else 404
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc


@router.post("/{borehole_id}/display-layout/reset", dependencies=[Depends(require_permission("workspace.edit"))], response_model=DisplayLayoutOut)
def reset_display_layout(
    borehole_id: int, db: Session = Depends(get_db)
) -> DisplayLayoutOut:
    try:
        layout = service.reset_borehole_display_layout(db, borehole_id)
        publish_workbench_event(
            "workbench.layout.reset",
            borehole_id=borehole_id,
            entity="display_layout",
            operation="reset",
            payload={"layout_id": layout.id},
        )
        return layout
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{borehole_id}/approve-export", dependencies=[Depends(require_permission("export.manage"))], response_model=BoreholeStatusOut)
def approve_borehole_for_export(
    borehole_id: int, db: Session = Depends(get_db)
) -> BoreholeStatusOut:
    try:
        status = service.approve_borehole_for_export(db, borehole_id)
        publish_workbench_event(
            "workbench.status.updated",
            borehole_id=borehole_id,
            entity="borehole",
            operation="updated",
            payload={"workflow_status": status.workflow_status},
        )
        return status
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{borehole_id}/revisions", response_model=list[RevisionOut])
def get_revisions(borehole_id: int, db: Session = Depends(get_db)) -> list[RevisionOut]:
    try:
        return service.list_revisions(db, borehole_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{borehole_id}/revisions/compare", response_model=RevisionCompareOut)
def compare_revisions_endpoint(
    borehole_id: int,
    from_revision: int,
    to_revision: int,
    db: Session = Depends(get_db),
) -> RevisionCompareOut:
    try:
        return service.compare_revisions(db, borehole_id, from_revision, to_revision)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{borehole_id}/revisions/{revision_number}/restore", dependencies=[Depends(require_permission("workspace.edit"))], response_model=RevisionOut)
def restore_revision_endpoint(
    borehole_id: int,
    revision_number: int,
    payload: RevisionRestoreRequest | None = None,
    db: Session = Depends(get_db),
    user=Depends(current_user),
) -> RevisionOut:
    try:
        actor = user.display_name or user.username
        reason = payload.change_reason if payload else None
        new_revision = service.restore_revision(db, borehole_id, revision_number, actor, reason)
        publish_workbench_event(
            "workbench.revision.restored",
            borehole_id=borehole_id,
            entity="revision",
            operation="restored",
            payload={"revision_number": new_revision.revision_number, "actor": actor},
        )
        return RevisionOut.model_validate(new_revision)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
