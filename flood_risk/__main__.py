from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .analysis import largest_rank_shifts, run_analysis
from .charts import save_charts
from .config import LARGER, RESULTS_DIR, SMALLER
from .data import load_from_archives, load_study_area, save_study_area
from .export import save_layers, save_map, save_tables
from .texts import MAP_LIMITATIONS, conclusions


def _header(text: str) -> None:
    print(f"\n=== {text} ===")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Project 5: flood hazard in Odra valley municipalities.")
    parser.add_argument(
        "--from-archives",
        action="store_true",
        help="Rebuild data/study_area.gpkg from the PRG and MZP ZIP archives in the project directory.",
    )
    parser.add_argument("--output", type=Path, default=RESULTS_DIR, help="Output directory.")
    args = parser.parse_args(argv)

    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", None)

    exploration = None
    if args.from_archives:
        area, exploration = load_from_archives()
        save_study_area(area)
        _header("PART A: source data exploration (items 1–4)")
        print(exploration.to_string(index=False))
    else:
        area = load_study_area()

    results = run_analysis(area)

    _header("PART B: hazard extent (items 5–8)")
    print(f"Area of the studied municipalities: {area.municipalities['area_km2'].sum():.2f} km²")
    print(results.coverage.round(3).to_string(index=False))
    print(
        f"Part of the {SMALLER.short_name} extent outside the {LARGER.short_name} extent: "
        f"{results.smaller_outside_larger_km2:.6f} km²"
    )

    _header("PART C: flood hazard by municipality (items 9–12)")
    print(results.municipality_hazard.round(3).to_string(index=False))
    print("\nLargest rank shifts:")
    print(
        largest_rank_shifts(results.municipality_hazard)[["scenario", "label", "rank_shift"]].to_string(
            index=False
        )
    )

    _header("PART D: extended spatial analysis (items 13–16)")
    print(
        f"Area only in the {LARGER.short_name} scenario: {results.difference['area_km2'].sum():.4f} km² "
        f"({len(results.difference)} polygons)"
    )
    print(results.increase.round(3).to_string(index=False))
    print(results.dissolve.round(4).to_string(index=False))
    print("\nItem 16. Limitations of flood hazard maps:\n" + MAP_LIMITATIONS)

    _header("PART E: conclusions (item 18)")
    for i, conclusion in enumerate(conclusions(results), start=1):
        print(f"{i}. {conclusion}")

    save_tables(results, args.output, exploration)
    save_layers(results, args.output / "results.gpkg")
    charts = save_charts(results, args.output)
    save_map(results, args.output / "folium_map.html")
    print(f"\nSaved tables, layers, {len(charts)} charts and the Folium map to: {args.output}")


if __name__ == "__main__":
    main()
