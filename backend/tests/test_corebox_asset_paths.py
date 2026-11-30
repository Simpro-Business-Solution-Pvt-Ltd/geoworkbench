"""Manifest path regression: the same strip must resolve on Linux and Windows."""
from pathlib import Path

import pytest

from app.domains.boreholes.service import corebox_asset_name, corebox_asset_url


@pytest.mark.parametrize("manifest", [
    "MTSE-65(PBH 62)/core-strips/PBH-62/001.jpg",
    r"MTSE-65(PBH 62)\core-strips\PBH-62\001.jpg",
    r"core-strips\PBH-62\001.jpg",
])
def test_manifest_strip_resolves_with_portable_url(tmp_path: Path, manifest: str) -> None:
    strip = tmp_path / "core-strips" / "PBH-62" / "001.jpg"
    strip.parent.mkdir(parents=True)
    strip.write_bytes(b"test-strip")
    name = corebox_asset_name(manifest)
    assert name == "core-strips/PBH-62/001.jpg"
    assert corebox_asset_url(tmp_path, name) == (
        f"/assets/corebox/core-strips/PBH-62/001.jpg?v={int(strip.stat().st_mtime)}"
    )


@pytest.mark.parametrize("manifest", [None, ""])
def test_absent_strip_has_no_asset_name(manifest: str | None) -> None:
    assert corebox_asset_name(manifest) is None


def test_missing_strip_does_not_advertise_a_broken_url(tmp_path: Path) -> None:
    assert corebox_asset_url(tmp_path, "core-strips/PBH-62/missing.jpg") is None
    assert corebox_asset_url(tmp_path, None) is None
