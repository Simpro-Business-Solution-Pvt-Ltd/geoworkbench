"""Permission-contract regression checks for protected GeoWorkbench APIs.

Guards the SIM-1098 release blocker: every protected route family must reject
unauthenticated calls (401), accept a valid session token (2xx), enforce the
system-admin role where required (403 for non-admins), while the public
authentication surface stays reachable without a session.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base, get_db
from app.domains.ai.router import router as ai_router
from app.domains.auth.router import router as auth_router
from app.domains.boreholes.router import router as boreholes_router
from app.domains.correlation.router import router as correlation_router
from app.domains.exports.router import router as exports_router
from app.domains.imports.router import router as imports_router
from app.domains.validation.router import router as validation_router

# (method, path) representative of each protected route family. All return 200
# for an empty database, so the authenticated assertions do not need fixtures.
PROTECTED_READ_ROUTES = [
    ("GET", "/api/boreholes"),
    ("GET", "/api/ai/provider-status"),
    ("GET", "/api/correlation/observations?borehole_ids=1"),
    ("GET", "/api/exports/profiles/source-fields"),
    ("GET", "/api/imports/source-files"),
]


@pytest.fixture()
def api_client(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'permissions.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def database():
        with sessions() as db:
            yield db

    app = FastAPI()
    app.include_router(auth_router, prefix="/api/auth")
    app.include_router(boreholes_router, prefix="/api/boreholes")
    app.include_router(ai_router, prefix="/api/ai")
    app.include_router(correlation_router, prefix="/api/correlation")
    app.include_router(exports_router, prefix="/api/exports")
    app.include_router(imports_router, prefix="/api/imports")
    app.include_router(validation_router, prefix="/api/validation")
    app.dependency_overrides[get_db] = database
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    engine.dispose()


def _login(client, username, password):
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_protected_route_families_reject_unauthenticated_requests(api_client) -> None:
    for method, path in PROTECTED_READ_ROUTES:
        response = api_client.request(method, path)
        assert response.status_code == 401, f"{method} {path} must require a session, got {response.status_code}"

    # Validation run is a POST; the auth gate must fire before any handler logic.
    assert api_client.post("/api/validation/boreholes/1/run").status_code == 401


def test_protected_route_families_accept_a_valid_session(api_client) -> None:
    headers = _login(api_client, "geologist", "geologist123")
    for method, path in PROTECTED_READ_ROUTES:
        response = api_client.request(method, path, headers=headers)
        assert response.status_code == 200, f"{method} {path} should succeed with a token, got {response.status_code}: {response.text}"

    # A valid token reaches the handler: a missing borehole is a 404, not a 401.
    missing = api_client.post("/api/validation/boreholes/9999/run", headers=headers)
    assert missing.status_code == 404, missing.text


def test_admin_only_routes_enforce_the_admin_role(api_client) -> None:
    non_admin = _login(api_client, "field", "field123")
    admin = _login(api_client, "geologist", "geologist123")
    payload = {
        "name": "Permission contract profile",
        "mapping": {
            "kind": "tabular_intervals",
            "detect": {"sheet": "Intervals"},
            "header_row": 1,
            "borehole": {"source": "selected"},
            "depth": {"from": "From", "to": "To"},
            "fields": {"lithology": "Rock", "rqd": "RQD", "recovery_percent": "Recovery", "seam_name": "Seam"},
        },
    }

    denied = api_client.post("/api/imports/profiles", headers=non_admin, json=payload)
    assert denied.status_code == 403, denied.text

    allowed = api_client.post("/api/imports/profiles", headers=admin, json=payload)
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["name"] == "Permission contract profile"


def test_public_authentication_surface_stays_open(api_client) -> None:
    # The login endpoint is reachable without any session token.
    bad = api_client.post("/api/auth/login", json={"username": "geologist", "password": "not-a-real-password"})
    assert bad.status_code == 401, "login must be reachable (credential error, not an auth gate)"

    good = api_client.post("/api/auth/login", json={"username": "field", "password": "field123"})
    assert good.status_code == 200, good.text
    assert good.json()["token"]
