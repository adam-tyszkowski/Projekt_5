from __future__ import annotations

from dataclasses import dataclass

import geopandas as gpd
import numpy as np
import pandas as pd

from .config import LARGER, M2_PER_KM2, METRIC_CRS, SCENARIOS, SCENARIOS_BY_CODE, SMALLER, Scenario
from .data import StudyArea, repair_polygons

KEY_COLUMNS = ["teryt", "label", "area_km2"]


def _km2(gdf: gpd.GeoDataFrame | gpd.GeoSeries) -> pd.Series:
    return gdf.geometry.area / M2_PER_KM2


def scenario_coverage(area: StudyArea) -> pd.DataFrame:
    total_area = area.municipalities["area_km2"].sum()
    rows = []
    for scenario in SCENARIOS:
        zone = area.hazard_zones[scenario.code]
        polygon_sum = _km2(zone).sum()
        extent = zone.union_all().area / M2_PER_KM2
        rows.append(
            {
                "scenario": scenario.name,
                "polygon_count": len(zone),
                "polygon_sum_km2": polygon_sum,
                "extent_km2": extent,
                "overlap_excess_km2": polygon_sum - extent,
                "share_of_area_pct": extent / total_area * 100,
            }
        )
    table = pd.DataFrame(rows)
    table["ratio_to_smaller"] = table["extent_km2"] / table["extent_km2"].iloc[0]
    return table


def area_outside(zone: gpd.GeoDataFrame, other: gpd.GeoDataFrame) -> float:
    return zone.union_all().difference(other.union_all()).area / M2_PER_KM2


def intersect_with_municipalities(
    zone: gpd.GeoDataFrame, municipalities: gpd.GeoDataFrame
) -> gpd.GeoDataFrame:
    intersection = gpd.overlay(
        zone, municipalities[KEY_COLUMNS + ["geometry"]], how="intersection", keep_geom_type=True
    )
    intersection["fragment_km2"] = _km2(intersection)
    return intersection


def _area_by_municipality(intersection: gpd.GeoDataFrame) -> pd.Series:
    return _km2(intersection.dissolve(by="teryt"))


def _rank(values: pd.Series) -> pd.Series:
    return values.rank(ascending=False, method="min").astype(int)


def municipality_hazard(
    municipalities: gpd.GeoDataFrame, intersection: gpd.GeoDataFrame, scenario_name: str
) -> pd.DataFrame:
    table = pd.DataFrame(municipalities[KEY_COLUMNS])
    table.insert(0, "scenario", scenario_name)
    hazard = table["teryt"].map(_area_by_municipality(intersection)).fillna(0.0)
    table["hazard_km2"] = hazard
    table["hazard_ha"] = hazard * 100
    table["hazard_share_pct"] = hazard / table["area_km2"] * 100
    table["rank_area"] = _rank(table["hazard_km2"])
    table["rank_share"] = _rank(table["hazard_share_pct"])
    table["rank_shift"] = table["rank_area"] - table["rank_share"]
    table["abs_rank_shift"] = table["rank_shift"].abs()
    return table.sort_values("rank_area").reset_index(drop=True)


def largest_rank_shifts(table: pd.DataFrame) -> pd.DataFrame:
    largest = table.groupby("scenario")["abs_rank_shift"].transform("max")
    return table[(table["abs_rank_shift"] == largest) & (largest > 0)]


def scenario_difference(
    larger: gpd.GeoDataFrame, smaller: gpd.GeoDataFrame, description: str
) -> gpd.GeoDataFrame:
    geometry = gpd.GeoSeries([larger.union_all()], crs=METRIC_CRS).difference(smaller.union_all())
    difference = repair_polygons(gpd.GeoDataFrame({"description": [description]}, geometry=geometry))
    difference["area_km2"] = _km2(difference)
    return difference


def _scenario_columns(hazard_table: pd.DataFrame, scenario: Scenario) -> pd.DataFrame:
    rows = hazard_table[hazard_table["scenario"] == scenario.name]
    return rows.set_index("teryt")[["hazard_km2", "hazard_share_pct"]].rename(
        columns={
            "hazard_km2": f"hazard_{scenario.code}_km2",
            "hazard_share_pct": f"share_{scenario.code}_pct",
        }
    )


def increase_by_municipality(
    municipalities: gpd.GeoDataFrame, hazard_table: pd.DataFrame, difference: gpd.GeoDataFrame
) -> pd.DataFrame:
    small, large = SMALLER.code, LARGER.code
    increase = (
        municipalities.set_index("teryt")[["label", "area_km2"]]
        .join(_scenario_columns(hazard_table, SMALLER))
        .join(_scenario_columns(hazard_table, LARGER))
    )
    only_larger = _area_by_municipality(
        intersect_with_municipalities(difference[["description", "geometry"]], municipalities)
    )
    increase[f"only_{large}_km2"] = only_larger.reindex(increase.index).fillna(0.0)
    increase["increase_km2"] = increase[f"hazard_{large}_km2"] - increase[f"hazard_{small}_km2"]
    increase["relative_increase_pct"] = (
        increase["increase_km2"] / increase[f"hazard_{small}_km2"].replace(0, np.nan) * 100
    )
    increase["share_increase_pp"] = increase[f"share_{large}_pct"] - increase[f"share_{small}_pct"]
    total = increase["increase_km2"].sum()
    increase["share_of_total_increase_pct"] = increase["increase_km2"] / total * 100 if total > 0 else 0.0
    return increase.sort_values("increase_km2", ascending=False).reset_index()


DISSOLVE_STAGES = {
    "1_clipped_records": "Before dissolve\n(records)",
    "2_exploded_polygons": "Before dissolve\n(exploded)",
    "3_dissolved_whole": "After dissolve\n(whole)",
    "4_dissolved_exploded": "After dissolve + explode\n(connected parts)",
    "5_dissolved_by_river": "After dissolve\n(by river)",
    "6_overlay_fragments": "Overlay with municipalities\n(fragments)",
    "7_overlay_by_municipality": "Overlay with municipalities\n(dissolved)",
}


def dissolve_comparison(
    scenario_name: str, zone: gpd.GeoDataFrame, intersection: gpd.GeoDataFrame
) -> tuple[pd.DataFrame, dict[str, gpd.GeoDataFrame]]:
    whole = zone.dissolve().reset_index(drop=True)
    by_river = zone.dissolve(by="NAZWA_MPHP", as_index=False, dropna=False)
    stages = dict(
        zip(
            DISSOLVE_STAGES,
            [
                zone,
                zone.explode(index_parts=False),
                whole,
                whole.explode(index_parts=False),
                by_river,
                intersection,
                intersection.dissolve(by="teryt", as_index=False),
            ],
            strict=True,
        )
    )
    rows = []
    for stage, layer in stages.items():
        areas = _km2(layer)
        rows.append(
            {
                "scenario": scenario_name,
                "stage": stage,
                "geometry_count": len(layer),
                "geometry_types": ", ".join(sorted(layer.geom_type.unique())),
                "total_area_km2": areas.sum(),
                "mean_area_km2": areas.mean(),
                "max_area_km2": areas.max(),
            }
        )
    return pd.DataFrame(rows), {"dissolved": whole, "dissolved_by_river": by_river}


@dataclass
class AnalysisResults:
    study_area: StudyArea
    coverage: pd.DataFrame
    smaller_outside_larger_km2: float
    intersections: dict[str, gpd.GeoDataFrame]
    municipality_hazard: pd.DataFrame
    difference: gpd.GeoDataFrame
    increase: pd.DataFrame
    dissolve: pd.DataFrame
    dissolve_layers: dict[str, gpd.GeoDataFrame]

    @property
    def municipalities(self) -> gpd.GeoDataFrame:
        return self.study_area.municipalities

    def for_scenario(self, code: str) -> pd.DataFrame:
        name = SCENARIOS_BY_CODE[code].name
        return self.municipality_hazard[self.municipality_hazard["scenario"] == name]


def run_analysis(area: StudyArea) -> AnalysisResults:
    zones, municipalities = area.hazard_zones, area.municipalities
    intersections = {
        scenario.code: intersect_with_municipalities(zones[scenario.code], municipalities)
        for scenario in SCENARIOS
    }
    hazard_table = pd.concat(
        [
            municipality_hazard(municipalities, intersections[scenario.code], scenario.name)
            for scenario in SCENARIOS
        ],
        ignore_index=True,
    )
    difference = scenario_difference(
        zones[LARGER.code],
        zones[SMALLER.code],
        description=f"Only in {LARGER.short_name} ({LARGER.short_name} minus {SMALLER.short_name})",
    )

    dissolve_tables, dissolve_layers = [], {}
    for scenario in SCENARIOS:
        table, layers = dissolve_comparison(scenario.name, zones[scenario.code], intersections[scenario.code])
        dissolve_tables.append(table)
        dissolve_layers |= {f"d_{name}_{scenario.code}": gdf for name, gdf in layers.items()}

    return AnalysisResults(
        study_area=area,
        coverage=scenario_coverage(area),
        smaller_outside_larger_km2=area_outside(zones[SMALLER.code], zones[LARGER.code]),
        intersections=intersections,
        municipality_hazard=hazard_table,
        difference=difference,
        increase=increase_by_municipality(municipalities, hazard_table, difference),
        dissolve=pd.concat(dissolve_tables, ignore_index=True),
        dissolve_layers=dissolve_layers,
    )
