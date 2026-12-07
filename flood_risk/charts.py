from __future__ import annotations

import math
from pathlib import Path

import geopandas as gpd
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib import patheffects
from matplotlib.figure import Figure

from .analysis import DISSOLVE_STAGES, AnalysisResults
from .config import (
    BAR_COLOR,
    DIFFERENCE_COLOR,
    HIGHLIGHT_COLOR,
    LARGER,
    SCENARIOS,
    SCENARIOS_BY_CODE,
    SMALLER,
)


def _two_line(label: str) -> str:
    return label.replace(" (", "\n(")


def _label_municipalities(ax, municipalities: gpd.GeoDataFrame, texts=None, colors=None) -> None:
    for i, row in enumerate(municipalities.itertuples()):
        point = row.geometry.representative_point()
        text = texts[i] if texts is not None else _two_line(row.label)
        color, outline = colors[i] if colors is not None else ("#111111", "white")
        ax.annotate(
            text,
            (point.x, point.y),
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            color=color,
            path_effects=[patheffects.withStroke(linewidth=2.2, foreground=outline)],
        )


def _percent(value: float) -> str:
    return "n/d" if math.isnan(value) else f"{value:+.1f}%"


def _label_bars(ax, bars, texts, offset: float) -> None:
    for bar, text in zip(bars, texts, strict=True):
        ax.text(
            bar.get_width() + offset,
            bar.get_y() + bar.get_height() / 2,
            text,
            va="center",
            fontsize=8.5,
        )


def coverage_map(results: AnalysisResults, code: str = LARGER.code) -> Figure:
    scenario = SCENARIOS_BY_CODE[code]
    fig, ax = plt.subplots(figsize=(9, 9))
    results.municipalities.plot(ax=ax, facecolor="#f8f9fa", edgecolor="black", linewidth=1)
    results.study_area.hazard_zones[code].plot(ax=ax, color=scenario.color, alpha=0.7)
    _label_municipalities(ax, results.municipalities)
    ax.set_title(f"Zasięg zagrożenia powodziowego – scenariusz {scenario.name}")
    ax.set_axis_off()
    return fig


def scenario_comparison_chart(results: AnalysisResults) -> Figure:
    table = results.coverage
    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.bar(table["scenario"], table["extent_km2"], color=[s.color for s in SCENARIOS])
    for bar, (_, row) in zip(bars, table.iterrows(), strict=True):
        ax.annotate(
            f"{row['extent_km2']:.1f} km²\n({row['share_of_area_pct']:.1f}% obszaru)",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center",
            va="bottom",
        )
    ax.set_ylim(0, table["extent_km2"].max() * 1.2)
    ax.set_ylabel("Powierzchnia zagrożona [km²]")
    ax.set_title("Porównanie scenariuszy zagrożenia powodziowego")
    return fig


def ranking_chart(results: AnalysisResults, code: str, highlighted: str | None = None, ax=None) -> Figure:
    table = results.for_scenario(code).sort_values("hazard_km2")
    fig, ax = (ax.figure, ax) if ax is not None else plt.subplots(figsize=(7, 5))
    colors = [HIGHLIGHT_COLOR if teryt == highlighted else BAR_COLOR for teryt in table["teryt"]]
    bars = ax.barh(table["label"], table["hazard_km2"], color=colors)
    largest = table["hazard_km2"].max() or 1.0
    _label_bars(
        ax,
        bars,
        [
            f"#{row.rank_area} | {row.hazard_km2:.2f} km² ({row.hazard_share_pct:.1f}%)"
            for row in table.itertuples()
        ],
        offset=largest * 0.02,
    )
    ax.set_xlim(0, largest * 1.65)
    ax.set_xlabel("Powierzchnia zagrożona [km²]")
    ax.set_title(f"Ranking gmin – {SCENARIOS_BY_CODE[code].name}")
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    return fig


def rankings_chart(results: AnalysisResults) -> Figure:
    fig, axes = plt.subplots(len(SCENARIOS), 2, figsize=(13, 8), constrained_layout=True)
    for (ax_area, ax_share), scenario in zip(axes, SCENARIOS, strict=True):
        ranking_chart(results, scenario.code, ax=ax_area)
        table = results.for_scenario(scenario.code).sort_values("hazard_share_pct")
        bars = ax_share.barh(table["label"], table["hazard_share_pct"], color="#2e8b57")
        largest = table["hazard_share_pct"].max() or 1.0
        _label_bars(
            ax_share,
            bars,
            [
                f"#{row.rank_share} {row.hazard_share_pct:.2f}% "
                + (f"({row.rank_shift:+d} poz.)" if row.rank_shift else "(bez zmian)")
                for row in table.itertuples()
            ],
            offset=largest * 0.02,
        )
        ax_share.set_xlim(0, largest * 1.5)
        ax_share.set_xlabel("Udział w powierzchni gminy [%]")
        ax_share.set_title(f"Ranking wg udziału – {scenario.name}")
    fig.suptitle("Rankingi gmin: powierzchnia bezwzględna a udział procentowy", fontweight="bold")
    return fig


def share_choropleth(results: AnalysisResults, code: str, highlighted: str | None = None) -> Figure:
    municipalities = results.municipalities.merge(
        results.for_scenario(code)[["teryt", "hazard_share_pct"]], on="teryt"
    )
    fig, ax = plt.subplots(figsize=(7, 6))
    municipalities.plot(
        column="hazard_share_pct",
        cmap="YlGnBu",
        legend=True,
        edgecolor="black",
        linewidth=0.9,
        legend_kwds={"label": "Udział powierzchni zagrożonej w gminie [%]"},
        ax=ax,
    )
    if highlighted is not None:
        municipalities[municipalities["teryt"] == highlighted].plot(
            ax=ax, facecolor="none", edgecolor=HIGHLIGHT_COLOR, linewidth=2.8
        )
    low, high = municipalities["hazard_share_pct"].min(), municipalities["hazard_share_pct"].max()
    dark = (municipalities["hazard_share_pct"] >= low + (high - low) * 0.55) & (high > low)
    _label_municipalities(
        ax,
        municipalities,
        texts=[f"{_two_line(row.label)}\n{row.hazard_share_pct:.1f}%" for row in municipalities.itertuples()],
        colors=[("white", "#081d58") if is_dark else ("#111111", "white") for is_dark in dark],
    )
    ax.set_title(f"Udział powierzchni zagrożonej – {SCENARIOS_BY_CODE[code].name}")
    ax.set_axis_off()
    return fig


def difference_and_increase_chart(results: AnalysisResults) -> Figure:
    fig, (ax_map, ax_bar) = plt.subplots(
        1, 2, figsize=(14, 7), gridspec_kw={"width_ratios": [1.15, 1.0]}, constrained_layout=True
    )
    results.municipalities.plot(ax=ax_map, facecolor="#f8f9fa", edgecolor="#222222", linewidth=1.0)
    results.study_area.hazard_zones[SMALLER.code].plot(ax=ax_map, color=SMALLER.color, alpha=0.85)
    results.difference.plot(ax=ax_map, color=DIFFERENCE_COLOR, alpha=0.85)
    _label_municipalities(ax_map, results.municipalities)
    ax_map.legend(
        handles=[
            mpatches.Patch(color=SMALLER.color, label=f"Zasięg {SMALLER.name}"),
            mpatches.Patch(color=DIFFERENCE_COLOR, label=f"Wyłącznie {LARGER.name}"),
        ],
        loc="lower left",
    )
    ax_map.set_title(f"Obszary występujące wyłącznie w scenariuszu {LARGER.short_name}")
    ax_map.set_axis_off()

    increase = results.increase.sort_values("increase_km2")
    bars = ax_bar.barh(increase["label"], increase["increase_km2"], color=DIFFERENCE_COLOR)
    largest = increase["increase_km2"].max() or 1.0
    _label_bars(
        ax_bar,
        bars,
        [
            f"{row.increase_km2:+.2f} km² ({_percent(row.relative_increase_pct)} | "
            f"{row.share_increase_pp:+.2f} p.p.)"
            for row in increase.itertuples()
        ],
        offset=largest * 0.02,
    )
    ax_bar.set_xlim(0, largest * 1.6)
    ax_bar.set_xlabel("Przyrost powierzchni zagrożonej [km²]")
    ax_bar.set_title(f"Przyrost zagrożenia: {SMALLER.short_name} → {LARGER.short_name}")
    return fig


def dissolve_chart(results: AnalysisResults) -> Figure:
    stages = list(DISSOLVE_STAGES)[:5]
    table = results.dissolve.pivot(index="stage", columns="scenario", values="geometry_count").loc[stages]
    fig, ax = plt.subplots(figsize=(10, 5.2), constrained_layout=True)
    width = 0.8 / len(SCENARIOS)
    for i, scenario in enumerate(SCENARIOS):
        positions = [j + (i - (len(SCENARIOS) - 1) / 2) * width for j in range(len(stages))]
        bars = ax.bar(positions, table[scenario.name], width=width, color=scenario.color, label=scenario.name)
        ax.bar_label(bars, fontsize=9)
    ax.set_xticks(range(len(stages)), [DISSOLVE_STAGES[stage] for stage in stages], fontsize=9)
    ax.set_ylabel("Liczba geometrii")
    ax.set_title("Liczba geometrii przed i po dissolve()")
    ax.legend()
    return fig


def save_charts(results: AnalysisResults, directory: Path) -> list[Path]:
    figures = {
        "b_coverage_map.png": coverage_map(results),
        "b_scenario_comparison.png": scenario_comparison_chart(results),
        "c_municipality_rankings.png": rankings_chart(results),
        "d_difference_and_increase.png": difference_and_increase_chart(results),
        "d_dissolve.png": dissolve_chart(results),
        **{f"e_choropleth_{s.code}.png": share_choropleth(results, s.code) for s in SCENARIOS},
    }
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, fig in figures.items():
        path = directory / name
        fig.savefig(path, dpi=200, bbox_inches="tight")
        plt.close(fig)
        paths.append(path)
    return paths
