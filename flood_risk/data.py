from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import geopandas as gpd
import pandas as pd

from .config import (
    M2_PER_KM2,
    METRIC_CRS,
    MUNICIPALITIES_ARCHIVE,
    MUNICIPALITIES_SHP,
    MUNICIPALITY_CODES,
    MUNICIPALITY_TYPES,
    SCENARIOS,
    STUDY_AREA_GPKG,
    Scenario,
)

MUNICIPALITIES_LAYER = "municipalities"
DERIVED_COLUMNS = ["teryt", "name", "type", "label", "area_km2"]


@dataclass
class StudyArea:
    municipalities: gpd.GeoDataFrame
    hazard_zones: dict[str, gpd.GeoDataFrame]


def hazard_layer(code: str) -> str:
    return f"hazard_{code}"


def repair_polygons(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    result = gdf.copy()
    result["geometry"] = result.geometry.make_valid()
    result = result.explode(index_parts=False)
    result = result[result.geom_type == "Polygon"]
    return result.reset_index(drop=True)


def describe_municipalities(municipalities: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    result = municipalities.copy()
    result["teryt"] = result["JPT_KOD_JE"].astype(str).str.strip().str.zfill(7)
    result["name"] = result["JPT_NAZWA_"].astype(str)
    result["type"] = result["teryt"].str[-1].map(MUNICIPALITY_TYPES).fillna("other")
    result["label"] = result["name"] + " (" + result["type"] + ")"
    result["area_km2"] = result.geometry.area / M2_PER_KM2
    return result.sort_values("teryt").reset_index(drop=True)


def exploration_report(layers: dict[str, gpd.GeoDataFrame]) -> pd.DataFrame:
    rows = []
    for name, gdf in layers.items():
        attributes = gdf.drop(columns="geometry")
        rows.append(
            {
                "layer": name,
                "feature_count": len(gdf),
                "crs": gdf.crs.to_string() if gdf.crs else "none",
                "geometry_types": ", ".join(sorted(gdf.geom_type.dropna().unique())),
                "invalid_geometries": int((~gdf.is_valid).sum()),
                "empty_geometries": int((gdf.geometry.isna() | gdf.is_empty).sum()),
                "fields": ", ".join(attributes.columns),
                "fields_with_missing_values": ", ".join(attributes.columns[attributes.isna().any()]) or "-",
            }
        )
    return pd.DataFrame(rows)


def _archive_path(archive: Path, member: str) -> str:
    return f"zip://{archive}!{member}"


def _read_hazard_zone(scenario: Scenario, municipalities: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    path = _archive_path(scenario.archive, scenario.shapefile)
    source_crs = gpd.read_file(path, rows=1).crs
    mask = municipalities.to_crs(source_crs).union_all()
    return gpd.read_file(path, mask=mask).to_crs(METRIC_CRS)


def load_from_archives() -> tuple[StudyArea, pd.DataFrame]:
    all_municipalities = gpd.read_file(_archive_path(MUNICIPALITIES_ARCHIVE, MUNICIPALITIES_SHP))
    codes = all_municipalities["JPT_KOD_JE"].astype(str).str.zfill(7)
    municipalities = describe_municipalities(
        all_municipalities[codes.isin(MUNICIPALITY_CODES)].to_crs(METRIC_CRS)
    )
    missing = set(MUNICIPALITY_CODES) - set(municipalities["teryt"])
    if missing:
        raise ValueError(f"Municipalities missing from the PRG layer: {sorted(missing)}")

    raw_zones = {scenario.code: _read_hazard_zone(scenario, municipalities) for scenario in SCENARIOS}
    report = exploration_report(
        {MUNICIPALITIES_LAYER: municipalities}
        | {hazard_layer(code): zone for code, zone in raw_zones.items()}
    )
    zones = {
        code: gpd.clip(repair_polygons(zone), municipalities).reset_index(drop=True)
        for code, zone in raw_zones.items()
    }
    return StudyArea(municipalities=municipalities, hazard_zones=zones), report


def save_study_area(area: StudyArea, path: Path = STUDY_AREA_GPKG) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    area.municipalities.drop(columns=DERIVED_COLUMNS).to_file(path, layer=MUNICIPALITIES_LAYER, driver="GPKG")
    for code, zone in area.hazard_zones.items():
        zone.to_file(path, layer=hazard_layer(code), driver="GPKG")


def load_study_area(path: Path = STUDY_AREA_GPKG) -> StudyArea:
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run `python -m flood_risk --from-archives` with "
            "00_jednostki_administracyjne.zip, OZP_1.zip and OZP_10.zip in the project directory."
        )
    municipalities = describe_municipalities(
        gpd.read_file(path, layer=MUNICIPALITIES_LAYER).to_crs(METRIC_CRS)
    )
    zones = {
        scenario.code: gpd.read_file(path, layer=hazard_layer(scenario.code)).to_crs(METRIC_CRS)
        for scenario in SCENARIOS
    }
    return StudyArea(municipalities=municipalities, hazard_zones=zones)
