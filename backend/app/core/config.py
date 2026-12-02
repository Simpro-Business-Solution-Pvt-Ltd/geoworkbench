from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "GeoWorkbench API"
    api_prefix: str = "/api"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    repo_root: Path = Path(__file__).resolve().parents[3]
    database_url: str | None = None
    upload_root: Path | None = None
    export_root: Path | None = None
    # Copies of field/corebox photos, served read-only at /assets/field-photos so they can be shown
    # as core images. Only images go here; other uploads stay private under upload_root.
    field_photo_root: Path | None = None
    object_storage_provider: str = "local"
    s3_endpoint_url: str | None = None
    s3_bucket: str = "geoworkbench"
    s3_region: str = "us-east-1"
    s3_access_key: str | None = None
    s3_secret_key: str | None = None
    s3_force_path_style: bool = True
    s3_url_mode: str = "proxy"
    ai_provider: str = "rule_based"
    ai_base_url: str | None = "http://192.168.1.23:1234/v1"
    ai_model: str = "google/gemma-4-12b-qat"
    ai_timeout_seconds: float = 45
    auth_token_hours: float = 24
    auth_session_refresh_threshold_minutes: int = 30
    mobile_otp_minutes: int = 10
    web_base_url: str = "http://127.0.0.1:5173"
    entra_tenant_id: str | None = None
    entra_client_id: str | None = None
    entra_client_secret: str | None = None
    entra_redirect_uri: str = "http://localhost:8081/api/auth/entra/callback"
    entra_allowed_domain: str | None = None
    entra_default_role: str = "central_geologist"
    push_provider: str = "disabled"
    push_fcm_server_key: str | None = None
    push_apns_key_id: str | None = None
    push_apns_team_id: str | None = None
    push_apns_bundle_id: str | None = None
    redis_url: str | None = None
    cache_enabled: bool = False
    cache_prefix: str = "geoworkbench"
    cache_environment: str = "development"
    cache_schema_version: str = "v1"
    cache_default_ttl_seconds: int = 60
    cache_borehole_list_ttl_seconds: int = 30
    cache_workbench_ttl_seconds: int = 60
    cache_curve_window_ttl_seconds: int = 180
    cache_ai_summary_ttl_seconds: int = 300
    cache_connect_timeout_seconds: float = 1.0
    cache_socket_timeout_seconds: float = 1.0
    cache_failure_cooldown_seconds: float = 30.0
    realtime_redis_enabled: bool = False
    realtime_channel: str = "geoworkbench:realtime:v1"

    model_config = SettingsConfigDict(env_prefix="GEOWORKBENCH_", env_file=".env")

    @model_validator(mode="after")
    def set_default_database_url(self) -> "Settings":
        if self.database_url is None:
            self.database_url = f"sqlite:///{(self.repo_root / 'geoworkbench_dev.db').as_posix()}"
        if self.upload_root is None:
            self.upload_root = self.repo_root / "runtime-data" / "uploads"
        if self.export_root is None:
            self.export_root = self.repo_root / "runtime-data" / "exports"
        if self.field_photo_root is None:
            # Next to the uploads folder, so it lives in the same persistent runtime-data volume.
            self.field_photo_root = self.upload_root.parent / "core-photos"
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
