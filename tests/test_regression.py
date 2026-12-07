from __future__ import annotations

import pytest

from flood_risk.analysis import run_analysis
from flood_risk.config import MUNICIPALITY_CODES, STUDY_AREA_GPKG
from flood_risk.data import load_study_area

pytestmark = pytest.mark.skipif(not STUDY_AREA_GPKG.exists(), reason="data/study_area.gpkg is missing")


@pytest.fixture(scope="module")
def real_results():
    return run_analysis(load_study_area())


def test_study_area(real_results):
    assert sorted(real_results.municipalities["teryt"]) == sorted(MUNICIPALITY_CODES)
    assert real_results.municipalities["area_km2"].sum() == pytest.approx(512.70, abs=0.01)
    for zone in real_results.study_area.hazard_zones.values():
        assert zone.crs.to_epsg() == 2180
        assert zone.is_valid.all()


def test_scenario_extent(real_results):
    extent = real_results.coverage.set_index("scenario")["extent_km2"]
    assert extent["10% (once in 10 years)"] == pytest.approx(34.5092, abs=1e-4)
    assert extent["1% (once in 100 years)"] == pytest.approx(73.2882, abs=1e-4)


def test_municipality_totals_equal_scenario_extent(real_results):
    for code, zone in real_results.study_area.hazard_zones.items():
        total = real_results.for_scenario(code)["hazard_km2"].sum()
        assert total == pytest.approx(zone.union_all().area / 1e6, abs=1e-4)


def test_rural_olawa_in_the_1_percent_scenario(real_results):
    olawa = real_results.for_scenario("1").set_index("teryt").loc["0215042"]
    assert olawa["hazard_km2"] == pytest.approx(47.6782, abs=1e-4)
    assert olawa["hazard_share_pct"] == pytest.approx(20.3448, abs=1e-4)
    assert olawa["rank_area"] == 1


def test_difference_and_increase(real_results):
    assert real_results.difference["area_km2"].sum() == pytest.approx(73.2882 - 34.5092, abs=1e-3)
    leader = real_results.increase.iloc[0]
    assert leader["teryt"] == "0215042"
    assert leader["increase_km2"] == pytest.approx(leader["only_1_km2"], abs=1e-3)


def test_dissolve(real_results):
    counts = real_results.dissolve.set_index(["scenario", "stage"])["geometry_count"]
    assert counts["10% (once in 10 years)", "2_exploded_polygons"] == 33
    assert counts["10% (once in 10 years)", "4_dissolved_exploded"] == 32
    assert counts["1% (once in 100 years)", "5_dissolved_by_river"] == 3
