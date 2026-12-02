"""Access Matrix permissions are enforced on the API, and data routes need a signed-in user."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base, get_db
from app.domains.auth import service as auth_service
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def database():
        with sessions() as db:
            yield db

    with sessions() as db:
        auth_service.ensure_roles(db)
        for username, role in [("viewer1", "viewer"), ("field1", "site_geologist"), ("central1", "central_geologist")]:
            auth_service.create_user(db, username=username, display_name=username, role=role, password="Passw0rd!x", is_active=1)

    app.dependency_overrides[get_db] = database
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def _headers(client: TestClient, username: str) -> dict:
    response = client.post("/api/auth/login", json={"username": username, "password": "Passw0rd!x"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


@pytest.mark.parametrize(
    "path",
    ["/api/boreholes", "/api/exports/profiles", "/api/imports/profiles", "/api/quality-settings/default", "/api/diagnostics/health"],
)
def test_data_routes_need_a_signed_in_user(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 401


def test_export_download_needs_a_signed_in_user(client: TestClient) -> None:
    assert client.get("/api/exports/jobs/1/download").status_code == 401


def test_login_and_me_return_permissions(client: TestClient) -> None:
    viewer = client.post("/api/auth/login", json={"username": "viewer1", "password": "Passw0rd!x"}).json()
    assert viewer["permissions"] == ["workspace.view"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {viewer['token']}"}).json()
    assert me["permissions"] == ["workspace.view"]


def test_viewer_can_read_but_not_change_data(client: TestClient) -> None:
    headers = _headers(client, "viewer1")
    assert client.get("/api/boreholes", headers=headers).status_code == 200
    denied = [
        client.patch("/api/boreholes/intervals/any", headers=headers, json={"change_reason": "x", "remark": "x"}),
        client.post("/api/boreholes/1/approve-export", headers=headers),
        client.post("/api/exports/boreholes/1/jobs", headers=headers, json={"export_type": "corrected_lithology_csv"}),
        client.post("/api/boreholes/1/display-layout/reset", headers=headers),
        client.post("/api/validation/boreholes/1/run", headers=headers),
    ]
    for response in denied:
        assert response.status_code == 403, response.text
        assert "Permission required" in response.json()["detail"]


def test_site_geologist_cannot_edit_or_approve_but_can_capture(client: TestClient) -> None:
    headers = _headers(client, "field1")
    assert client.patch("/api/boreholes/intervals/any", headers=headers, json={"change_reason": "x"}).status_code == 403
    assert client.post("/api/boreholes/1/approve-export", headers=headers).status_code == 403
    created = client.post(
        "/api/mobile/boreholes",
        headers=headers,
        json={"project_code": "P", "site_code": "S", "borehole_code": "ACC-01", "total_depth": 10},
    )
    assert created.status_code == 200, created.text


def test_central_geologist_passes_the_permission_check(client: TestClient) -> None:
    headers = _headers(client, "central1")
    # Not a permission error: the interval simply does not exist.
    response = client.patch("/api/boreholes/intervals/missing", headers=headers, json={"change_reason": "x", "remark": "y"})
    assert response.status_code != 403, response.text


def test_access_matrix_change_takes_effect(client: TestClient) -> None:
    with next(app.dependency_overrides[get_db]()) as db:
        auth_service.set_role_permissions(db, "viewer", ["workspace.view", "workspace.edit"])
    headers = _headers(client, "viewer1")
    response = client.patch("/api/boreholes/intervals/missing", headers=headers, json={"change_reason": "x", "remark": "y"})
    assert response.status_code != 403, response.text
