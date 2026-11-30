"""Use Alembic-created schemas, so create_all cannot mask missing migrations."""
from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import create_engine, inspect, text

from app.core.config import get_settings
from app.db.models import SourceFile  # noqa: F401
from app.db.session import Base


def migration_config() -> Config:
    backend = Path(__file__).resolve().parents[1]
    config = Config(str(backend / "alembic.ini"))
    config.set_main_option("script_location", str(backend / "alembic"))
    return config


def assert_model_columns_present(engine) -> None:
    inspector = inspect(engine)
    # Check the migrated existing table before the application's startup bootstrap.
    # create_all adds extension tables, but cannot repair a missing column here.
    assert "client_photo_id" in {
        column["name"] for column in inspector.get_columns("source_files")
    }
    photo_index = next(
        index for index in inspector.get_indexes("source_files")
        if index["name"] == "uq_source_files_borehole_client_photo"
    )
    assert photo_index["unique"]
    assert photo_index["column_names"] == ["borehole_id", "client_photo_id"]
    Base.metadata.create_all(engine)  # Same extension-table bootstrap as init_db().
    inspector = inspect(engine)
    for table in Base.metadata.sorted_tables:
        actual = {column["name"] for column in inspector.get_columns(table.name)}
        assert set(table.columns.keys()) <= actual, f"Missing columns on {table.name}"


def test_fresh_migrations_and_startup_support_all_model_columns(tmp_path, monkeypatch) -> None:
    url = f"sqlite:///{tmp_path / 'fresh.db'}"
    monkeypatch.setattr(get_settings(), "database_url", url)
    command.upgrade(migration_config(), "head")
    engine = create_engine(url)
    try:
        assert_model_columns_present(engine)
    finally:
        engine.dispose()


@pytest.mark.parametrize("photo_schema_already_present", [False, True])
def test_0016_upgrade_preserves_existing_files(tmp_path, monkeypatch, photo_schema_already_present):
    url = f"sqlite:///{tmp_path / 'upgrade.db'}"
    monkeypatch.setattr(get_settings(), "database_url", url)
    config = migration_config()
    command.upgrade(config, "0016_correction_evidence")
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text(
                "INSERT INTO source_files "
                "(file_type, original_name, storage_path, status, uploaded_at) "
                "VALUES ('photo', 'preserved.jpg', 'preserved.jpg', 'uploaded', CURRENT_TIMESTAMP)"
            ))
            if photo_schema_already_present:
                connection.execute(text("ALTER TABLE source_files ADD COLUMN client_photo_id VARCHAR(160)"))
                connection.execute(text(
                    "CREATE UNIQUE INDEX uq_source_files_borehole_client_photo "
                    "ON source_files (borehole_id, client_photo_id)"
                ))
        command.upgrade(config, "head")
        assert_model_columns_present(engine)
        with engine.connect() as connection:
            row = connection.execute(text(
                "SELECT original_name, client_photo_id FROM source_files"
            )).one()
            assert tuple(row) == ("preserved.jpg", None)
    finally:
        engine.dispose()
