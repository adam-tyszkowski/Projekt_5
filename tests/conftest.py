from __future__ import annotations

import geopandas as gpd
import pytest
from shapely.geometry import box

from flood_risk.analysis import run_analysis
from flood_risk.data import StudyArea, describe_municipalities

X0, Y0 = 360_000, 360_000
KM = 1_000


def strip(start_km: float, end_km: float):
    return box(X0 + start_km * KM, Y0, X0 + end_km * KM, Y0 + KM)


def zone(*geometries) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame({"NAZWA_MPHP": ["Odra"] * len(geometries)}, geometry=list(geometries), crs=2180)


@pytest.fixture(scope="session")
def study_area() -> StudyArea:
    municipalities = gpd.GeoDataFrame(
        {"JPT_KOD_JE": ["0000011", "0000022"], "JPT_NAZWA_": ["A", "B"]},
        geometry=[strip(0, 1), strip(1, 3)],
        crs=2180,
    )
    return StudyArea(
        municipalities=describe_municipalities(municipalities),
        hazard_zones={"10": zone(strip(0.5, 1.5), strip(0.5, 1.0)), "1": zone(strip(0, 2))},
    )


@pytest.fixture(scope="session")
def results(study_area):
    return run_analysis(study_area)
