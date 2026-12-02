from pathlib import Path

from app.services.curve_units import resolve_curve_unit
from app.services.las_import import parse_las_file


def _write_las(path: Path, depth_unit: str, curves: list[str], rows: list[str]) -> Path:
    path.write_text(
        "\n".join(
            [
                "~Version Information",
                "VERS. 2.0 : CWLS LAS version",
                "WRAP. NO : One line per depth step",
                "~Well Information",
                f"STRT.{depth_unit} 100.0 : Start",
                "NULL. -99999 : Null value",
                "~Curve Information",
                f"DEPT.{depth_unit} : Depth",
                *curves,
                "~ASCII",
                *rows,
            ]
        ),
        encoding="utf-8",
    )
    return path


def _curve(parsed: dict, key: str) -> dict:
    return next(curve for curve in parsed["curves"] if curve["key"] == key)


def test_feet_depths_are_stored_in_metres(tmp_path: Path) -> None:
    las = _write_las(tmp_path / "ft.las", "FT", ["NG.API : Gamma"], ["100.0 50.0", "200.0 60.0"])

    parsed = parse_las_file(las)

    assert parsed["summary"]["min_depth"] == 30.48
    assert round(parsed["summary"]["max_depth"], 4) == 60.96
    assert parsed["depth_unit"] == {"source": "FT", "stored": "m", "factor": 0.3048}


def test_metre_depths_are_unchanged(tmp_path: Path) -> None:
    las = _write_las(tmp_path / "m.las", "M", ["NG.API : Gamma"], ["100.0 50.0"])

    parsed = parse_las_file(las)

    assert parsed["summary"]["min_depth"] == 100.0
    assert parsed["depth_unit"]["factor"] == 1.0


def test_curve_units_are_normalised_and_converted(tmp_path: Path) -> None:
    las = _write_las(
        tmp_path / "units.las",
        "M",
        ["DENS.G\\CC : Density", "CL.INCH : Caliper", "RS.OHMM : Resistivity", "NG.CPS : Gamma"],
        ["1.0 2.5 4.0 120.0 300.0"],
    )

    parsed = parse_las_file(las)
    rows = parsed["rows"]

    density = _curve(parsed, "density")
    assert density["unit"] == "g/cc" and density["source_unit"] == "G\\CC"
    caliper = _curve(parsed, "caliper")
    assert caliper["unit"] == "mm" and caliper["source_unit"] == "INCH"
    assert rows[0][caliper["index"]] == 4.0 * 25.4
    assert _curve(parsed, "resistivity")["unit"] == "ohm.m"
    # Counts cannot be converted to API units without the tool calibration, so they stay counts.
    gamma = _curve(parsed, "gamma")
    assert gamma["unit"] == "cps" and rows[0][gamma["index"]] == 300.0


def test_kg_per_m3_density_is_converted_to_g_per_cc(tmp_path: Path) -> None:
    las = _write_las(tmp_path / "kg.las", "M", ["DENS.KG/M3 : Density"], ["1.0 2450.0"])

    parsed = parse_las_file(las)

    density = _curve(parsed, "density")
    assert density["unit"] == "g/cc"
    assert density["max"] == 2.45
    assert density["unit_warnings"] == []


def test_caliper_labelled_mm_with_inch_values_is_flagged(tmp_path: Path) -> None:
    las = _write_las(tmp_path / "cal.las", "M", ["CL.MM : Caliper"], ["1.0 1.56", "2.0 3.30", "3.0 2.10"])

    parsed = parse_las_file(las)

    caliper = _curve(parsed, "caliper")
    assert caliper["unit"] == "mm"
    assert caliper["max"] == 3.30  # values are not silently rescaled
    assert any("inches" in message for message in caliper["unit_warnings"])
    assert any(message.startswith("CL:") for message in parsed["warnings"])


def test_unknown_unit_is_kept_and_reported() -> None:
    resolution = resolve_curve_unit("density", "LB/FT3")

    assert resolution.unit == "LB/FT3"
    assert resolution.factor == 1.0
    assert resolution.warnings


def test_las_import_fills_a_missing_total_depth(tmp_path: Path) -> None:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.db.models import Borehole, Project, Site
    from app.db.session import Base
    from app.services.las_import import import_las_curves

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    try:
        project = Project(code="UAT", name="UAT")
        borehole = Borehole(
            code="BH-FT", title="BH-FT", total_depth=0, workflow_status="created",
            site=Site(code="S1", name="S1", project=project),
        )
        db.add(project)
        db.commit()
        las = _write_las(tmp_path / "ft.las", "FT", ["NG.API : Gamma"], ["100.0 50.0", "400.0 60.0"])

        import_las_curves(db, borehole, las)

        db.refresh(borehole)
        assert borehole.total_depth == 121.92
    finally:
        db.close()
