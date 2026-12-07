from __future__ import annotations

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Polygon

from flood_risk.analysis import largest_rank_shifts
from flood_risk.config import LARGER, SMALLER
from flood_risk.data import describe_municipalities, exploration_report, repair_polygons
from flood_risk.texts import conclusions

BOWTIE = Polygon([(0, 0), (2, 2), (2, 0), (0, 2)])


def row(table: pd.DataFrame, teryt: str) -> pd.Series:
    return table.set_index("teryt").loc[teryt]


def test_repair_polygons_splits_bowtie_into_valid_polygons():
    repaired = repair_polygons(gpd.GeoDataFrame(geometry=[BOWTIE], crs=2180))
    assert len(repaired) == 2
    assert repaired.is_valid.all()
    assert set(repaired.geom_type) == {"Polygon"}


def test_describe_municipalities_pads_teryt_and_detects_type(study_area):
    described = describe_municipalities(study_area.municipalities.assign(JPT_KOD_JE=["11", "22"]))
    assert described["teryt"].tolist() == ["0000011", "0000022"]
    assert described["label"].tolist() == ["A (gm. miejska)", "B (gm. wiejska)"]
    assert described["area_km2"].tolist() == pytest.approx([1.0, 2.0])


def test_exploration_report_finds_missing_values_and_invalid_geometries():
    gdf = gpd.GeoDataFrame(
        {"OPIS": [None, "x"]}, geometry=[BOWTIE, Polygon([(0, 0), (1, 0), (1, 1)])], crs=2180
    )
    report = exploration_report({"layer": gdf}).iloc[0]
    assert report["invalid_geometries"] == 1
    assert report["fields_with_missing_values"] == "OPIS"
    assert report["crs"] == "EPSG:2180"


def test_coverage_counts_overlapping_polygons_once(results):
    coverage = results.coverage.set_index("scenario")
    ten = coverage.loc[SMALLER.name]
    assert ten["polygon_sum_km2"] == pytest.approx(1.5)
    assert ten["extent_km2"] == pytest.approx(1.0)
    assert ten["overlap_excess_km2"] == pytest.approx(0.5)
    assert ten["share_of_area_pct"] == pytest.approx(100 / 3)
    assert coverage.loc[LARGER.name, "ratio_to_smaller"] == pytest.approx(2.0)


def test_smaller_scenario_lies_within_larger(results):
    assert results.smaller_outside_larger_km2 == pytest.approx(0.0)


@pytest.mark.parametrize(
    ("code", "teryt", "hazard_km2", "share_pct"),
    [
        ("10", "0000011", 0.5, 50.0),
        ("10", "0000022", 0.5, 25.0),
        ("1", "0000011", 1.0, 100.0),
        ("1", "0000022", 1.0, 50.0),
    ],
)
def test_hazard_area_and_share_by_municipality(results, code, teryt, hazard_km2, share_pct):
    values = row(results.for_scenario(code), teryt)
    assert values["hazard_km2"] == pytest.approx(hazard_km2)
    assert values["hazard_ha"] == pytest.approx(hazard_km2 * 100)
    assert values["hazard_share_pct"] == pytest.approx(share_pct)


def test_rankings_and_rank_shift(results):
    table = results.for_scenario("1")
    columns = ["rank_area", "rank_share", "rank_shift"]
    assert row(table, "0000011")[columns].tolist() == [1, 1, 0]
    assert row(table, "0000022")[columns].tolist() == [1, 2, -1]


def test_no_rank_shift_is_not_reported_as_largest(results):
    table = results.municipality_hazard.assign(rank_shift=0, abs_rank_shift=0)
    assert largest_rank_shifts(table).empty


def test_largest_rank_shifts_per_scenario(results):
    shifts = largest_rank_shifts(results.municipality_hazard)
    assert set(shifts["teryt"]) == {"0000022"}
    assert len(shifts) == 2


def test_difference_contains_only_larger_scenario_areas(results):
    assert len(results.difference) == 2
    assert results.difference["area_km2"].sum() == pytest.approx(1.0)


def test_increase_by_municipality_matches_difference(results):
    increase = results.increase
    assert increase["increase_km2"].tolist() == pytest.approx([0.5, 0.5])
    assert increase["only_1_km2"].tolist() == pytest.approx([0.5, 0.5])
    a = row(increase, "0000011")
    assert a["relative_increase_pct"] == pytest.approx(100.0)
    assert a["share_increase_pp"] == pytest.approx(50.0)
    assert increase["share_of_total_increase_pct"].sum() == pytest.approx(100.0)


def test_dissolve_reduces_geometries_and_keeps_area(results):
    ten = results.dissolve.set_index(["scenario", "stage"]).loc[SMALLER.name]
    assert ten.loc["1_clipped_records", "geometry_count"] == 2
    assert ten.loc["3_dissolved_whole", "geometry_count"] == 1
    assert ten.loc["3_dissolved_whole", "total_area_km2"] == pytest.approx(1.0)
    assert ten.loc["7_overlay_by_municipality", "geometry_count"] == 2


def test_conclusions_describe_results(results):
    texts = conclusions(results)
    assert len(texts) == 3
    assert "A (gm. miejska)" in texts[0]
    assert "1.00 km²" in texts[1]
