import logging
import time
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.core.cache import get_cache_store
from app.core.config import get_settings
from app.db.init_db import init_db
from app.db.session import engine
from app.domains.ai.router import router as ai_router
from app.domains.auth.router import current_user, require_permission
from app.domains.auth.router import router as auth_router
from app.domains.boreholes.router import router as borehole_router
from app.domains.correlation.router import router as correlation_router
from app.domains.exports.router import router as exports_router
from app.domains.imports.router import router as imports_router
from app.domains.mobile.router import router as mobile_router
from app.domains.quality.router import router as quality_router
from app.domains.realtime.router import router as realtime_router
from app.domains.validation.router import router as validation_router

settings = get_settings()
logger = logging.getLogger("geoworkbench.api")
init_db()
app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

corebox_asset_root = settings.repo_root / "MTSE-65(PBH 62)"
if corebox_asset_root.exists():
    app.mount("/assets/corebox", StaticFiles(directory=corebox_asset_root), name="corebox")
else:
    logger.warning("optional corebox asset folder not found: %s", corebox_asset_root)
# Field and central photo uploads become core images; their copies are served from here.
settings.field_photo_root.mkdir(parents=True, exist_ok=True)
app.mount("/assets/field-photos", StaticFiles(directory=settings.field_photo_root), name="field-photos")
# Every data API needs a signed-in user who can view the workspace (Access Matrix "View workspace").
# Routes that change data add their own permission (see require_permission in each router).
# Auth handles its own sign-in routes, and realtime authenticates its event stream with a token.
VIEW_WORKSPACE = [Depends(require_permission("workspace.view"))]
app.include_router(borehole_router, prefix=f"{settings.api_prefix}/boreholes", tags=["boreholes"], dependencies=VIEW_WORKSPACE)
app.include_router(ai_router, prefix=f"{settings.api_prefix}/ai", tags=["ai"], dependencies=VIEW_WORKSPACE)
app.include_router(auth_router, prefix=f"{settings.api_prefix}/auth", tags=["auth"])
app.include_router(correlation_router, prefix=f"{settings.api_prefix}/correlation", tags=["correlation"], dependencies=VIEW_WORKSPACE)
app.include_router(exports_router, prefix=f"{settings.api_prefix}/exports", tags=["exports"], dependencies=VIEW_WORKSPACE)
app.include_router(imports_router, prefix=f"{settings.api_prefix}/imports", tags=["imports"], dependencies=VIEW_WORKSPACE)
app.include_router(mobile_router, prefix=f"{settings.api_prefix}/mobile", tags=["mobile"], dependencies=[Depends(current_user)])
app.include_router(quality_router, prefix=f"{settings.api_prefix}/quality-settings", tags=["quality-settings"], dependencies=VIEW_WORKSPACE)
app.include_router(realtime_router, prefix=f"{settings.api_prefix}/realtime", tags=["realtime"])
app.include_router(validation_router, prefix=f"{settings.api_prefix}/validation", tags=["validation"], dependencies=VIEW_WORKSPACE)


@app.middleware("http")
async def request_timing(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    response.headers["X-GeoWorkbench-Request-Ms"] = str(elapsed_ms)
    response.headers["X-Content-Type-Options"] = "nosniff"
    path = request.url.path
    if path.startswith(f"{settings.api_prefix}/auth/"):
        response.headers["Cache-Control"] = "no-store"
    elif path.startswith(f"{settings.api_prefix}/diagnostics/") or path == "/health":
        response.headers["Cache-Control"] = "no-store"
    elif path.startswith(f"{settings.api_prefix}/exports/jobs/") and path.endswith("/download"):
        response.headers["Cache-Control"] = "private, no-store"
    elif path.startswith("/assets/corebox/"):
        response.headers["Cache-Control"] = "private, no-store"
    elif path.startswith(f"{settings.api_prefix}/realtime/"):
        response.headers["Cache-Control"] = "no-cache"
    elif path.startswith(f"{settings.api_prefix}/"):
        response.headers["Cache-Control"] = "private, no-cache"
    if path.startswith(f"{settings.api_prefix}/"):
        vary = {item.strip() for item in response.headers.get("Vary", "").split(",") if item.strip()}
        vary.add("Authorization")
        response.headers["Vary"] = ", ".join(sorted(vary))
    logger.info(
        "request method=%s path=%s status=%s elapsed_ms=%s cache=%s",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
        response.headers.get("X-GeoWorkbench-Cache", "BYPASS"),
    )
    return response

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Shows storage paths and database errors, so it needs a signed-in user; /health stays public for probes.
@app.get(f"{settings.api_prefix}/diagnostics/health", dependencies=[Depends(current_user)])
def diagnostics_health() -> dict:
    database = "ok"
    database_detail = "select 1"
    try:
        with engine.connect() as connection:
            connection.execute(text("select 1"))
    except Exception as exc:  # pragma: no cover - defensive diagnostics path
        database = "error"
        database_detail = str(exc)
    return {
        "status": "ok" if database == "ok" else "degraded",
        "service": settings.app_name,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "database": {"status": database, "detail": database_detail},
        "cache": get_cache_store().health(),
        "ai": {"provider": settings.ai_provider, "model": settings.ai_model},
        "uploads": str(settings.upload_root),
        "exports": str(settings.export_root),
        "observability": {
            "request_timing_header": "X-GeoWorkbench-Request-Ms",
            "otel_ready": True,
        },
    }
