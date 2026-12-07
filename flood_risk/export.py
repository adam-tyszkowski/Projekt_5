from __future__ import annotations

from pathlib import Path

import pandas as pd

from .analysis import AnalysisResults
from .config import SCENARIOS
from .folium_map import MapLayers, build_map


def save_tables(results: AnalysisResults, directory: Path, exploration: pd.DataFrame | None = None) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    tables = {
        "a_data_exploration.csv": exploration,
        "b_scenario_coverage.csv": results.coverage,
        "c_municipality_hazard.csv": results.municipality_hazard,
        "d_increase_by_municipality.csv": results.increase,
        "d_dissolve_comparison.csv": results.dissolve,
    }
    for name, table in tables.items():
        if table is not None:
            table.round(6).to_csv(directory / name, index=False, encoding="utf-8-sig")


def save_layers(results: AnalysisResults, path: Path) -> None:
    path.unlink(missing_ok=True)
    layers = {
        **{f"c_overlay_{s.code}": results.intersections[s.code] for s in SCENARIOS},
        "d_scenario_difference": results.difference,
        "d_increase_by_municipality": results.municipalities[["teryt", "geometry"]].merge(
            results.increase, on="teryt"
        ),
        **results.dissolve_layers,
    }
    for name, gdf in layers.items():
        gdf.to_file(path, layer=name, driver="GPKG")


def save_map(results: AnalysisResults, path: Path) -> None:
    build_map(MapLayers(results), show_difference=True).save(str(path))
