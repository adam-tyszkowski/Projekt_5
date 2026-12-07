from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from flood_risk.analysis import DISSOLVE_STAGES, AnalysisResults, run_analysis
from flood_risk.charts import ranking_chart, share_choropleth
from flood_risk.config import LARGER, M2_PER_KM2, SCENARIOS, SCENARIOS_BY_CODE, SMALLER
from flood_risk.data import load_study_area
from flood_risk.folium_map import DEFAULT_MARGIN, WIDE_MARGIN, MapLayers, build_map
from flood_risk.texts import MAP_LIMITATIONS, conclusions

WHOLE_AREA = "Wszystkie gminy (cały obszar)"

COLUMN_LABELS = {
    "scenario": "Scenariusz",
    "teryt": "TERYT",
    "label": "Gmina",
    "river": "Rzeka",
    "area_km2": "Pow. gminy [km²]",
    "hazard_km2": "Pow. zagrożona [km²]",
    "hazard_ha": "Pow. zagrożona [ha]",
    "hazard_share_pct": "Udział zagrożenia [%]",
    "rank_area": "Pozycja wg powierzchni",
    "rank_share": "Pozycja wg udziału",
    "rank_shift": "Zmiana pozycji",
    "abs_rank_shift": "Zmiana pozycji (wartość bezwzględna)",
    "polygon_count": "Liczba poligonów",
    "polygon_sum_km2": "Suma poligonów [km²]",
    "extent_km2": "Zasięg [km²]",
    "overlap_excess_km2": "Nadmiar z nakładania [km²]",
    "share_of_area_pct": "Udział w obszarze [%]",
    "ratio_to_smaller": f"Krotność względem {SMALLER.short_name}",
    **{f"hazard_{s.code}_km2": f"Zagrożenie {s.short_name} [km²]" for s in SCENARIOS},
    **{f"share_{s.code}_pct": f"Udział {s.short_name} [%]" for s in SCENARIOS},
    f"only_{LARGER.code}_km2": f"Wyłącznie {LARGER.short_name} [km²]",
    "increase_km2": "Przyrost [km²]",
    "relative_increase_pct": "Przyrost względny [%]",
    "share_increase_pp": "Przyrost udziału [p.p.]",
    "share_of_total_increase_pct": "Udział w całym przyroście [%]",
    "stage": "Etap",
    "geometry_count": "Liczba geometrii",
    "geometry_types": "Typy geometrii",
    "total_area_km2": "Łączna pow. [km²]",
    "mean_area_km2": "Średnia pow. [km²]",
    "max_area_km2": "Maks. pow. [km²]",
}
STAGE_LABELS = {stage: label.replace("\n", " ") for stage, label in DISSOLVE_STAGES.items()}


@st.cache_resource(show_spinner="Trwa obliczanie analizy…")
def load() -> tuple[AnalysisResults, MapLayers]:
    results = run_analysis(load_study_area())
    layers = MapLayers(results)
    for name in ("municipalities", "zones", "difference", "extent", "animation_gif"):
        getattr(layers, name)
    return results, layers


@st.cache_data(show_spinner=False)
def map_html(
    municipality: str | None, scenarios: tuple[str, ...], difference: bool, animation: bool, wide: bool
) -> str:
    _, layers = load()
    fmap = build_map(
        layers,
        scenarios=scenarios,
        municipality=municipality,
        show_difference=difference,
        animation=animation,
        margin=WIDE_MARGIN if wide else DEFAULT_MARGIN,
    )
    return fmap.get_root().render()


def show_figure(fig) -> None:
    st.pyplot(fig)
    plt.close(fig)


def show_table(table: pd.DataFrame, decimals: int) -> None:
    st.dataframe(table.round(decimals).rename(columns=COLUMN_LABELS), hide_index=True)


def explorer_view(results: AnalysisResults, municipality: str | None, code: str) -> None:
    table = results.for_scenario(code)
    scenario = SCENARIOS_BY_CODE[code]
    if municipality is None:
        area = table["area_km2"].sum()
        hazard = table["hazard_km2"].sum()
        increase = results.increase["increase_km2"].sum()
        rank_area = rank_share = f"Cały obszar (liczba gmin: {len(table)})"
    else:
        row = table.set_index("teryt").loc[municipality]
        area, hazard = row["area_km2"], row["hazard_km2"]
        increase = results.increase.set_index("teryt").loc[municipality, "increase_km2"]
        rank_area = f"Pozycja {row['rank_area']} z {len(table)}"
        rank_share = f"Pozycja {row['rank_share']} z {len(table)}"

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Powierzchnia jednostki", f"{area:.2f} km²")
    col2.metric(
        f"Powierzchnia zagrożona ({scenario.short_name})", f"{hazard:.2f} km²", rank_area, delta_color="off"
    )
    col3.metric("Udział zagrożenia", f"{hazard / area * 100:.2f}%", rank_share, delta_color="off")
    col4.metric(f"Przyrost {SMALLER.short_name} → {LARGER.short_name}", f"{increase:+.2f} km²")

    map_column, info_column = st.columns([1.45, 1.0])
    with map_column:
        st.iframe(map_html(municipality, (code,), False, False, False), height=470)
    with info_column:
        st.subheader("Porównanie scenariuszy")
        if municipality is None:
            comparison = (
                results.municipality_hazard.groupby("scenario", sort=False)[
                    ["area_km2", "hazard_km2", "hazard_ha"]
                ]
                .sum()
                .reset_index()
            )
            comparison["hazard_share_pct"] = comparison["hazard_km2"] / comparison["area_km2"] * 100
        else:
            comparison = results.municipality_hazard[results.municipality_hazard["teryt"] == municipality][
                ["scenario", "hazard_km2", "hazard_ha", "hazard_share_pct", "rank_area", "rank_share"]
            ]
        show_table(comparison, 2)

        st.subheader("Powierzchnia zagrożona wg rzek")
        intersection = results.intersections[code]
        if municipality is not None:
            intersection = intersection[intersection["teryt"] == municipality]
        rivers = intersection.dissolve(by="NAZWA_MPHP", dropna=False).area / M2_PER_KM2
        show_table(
            rivers.sort_values(ascending=False).rename_axis("river").rename("hazard_km2").reset_index(), 3
        )


def choropleth_view(results: AnalysisResults, municipality: str | None, code: str) -> None:
    left, right = st.columns(2)
    with left:
        st.subheader("Kartogram udziału powierzchni zagrożonej")
        show_figure(share_choropleth(results, code, highlighted=municipality))
    with right:
        st.subheader("Ranking gmin wg powierzchni zagrożonej")
        show_figure(ranking_chart(results, code, highlighted=municipality))

    st.subheader("Porównanie rankingów")
    show_table(results.for_scenario(code), 3)
    st.subheader("Zasięg scenariuszy w całym obszarze")
    show_table(results.coverage, 3)


def comparison_view(results: AnalysisResults) -> None:
    animation = st.checkbox(
        f"Pokaż na mapie animację narastania zalewu ({SMALLER.short_name} → {LARGER.short_name})", value=True
    )
    difference = st.checkbox(
        f"Wyróżnij obszary występujące wyłącznie w scenariuszu {LARGER.short_name}", value=False
    )
    all_scenarios = tuple(s.code for s in SCENARIOS)
    st.iframe(map_html(None, all_scenarios, difference, animation, True), height=560)

    left, right = st.columns(2)
    with left:
        st.subheader("Przyrost zagrożenia w gminach")
        show_table(results.increase, 3)
    with right:
        st.subheader("Liczba geometrii przed i po dissolve()")
        show_table(results.dissolve.assign(stage=results.dissolve["stage"].map(STAGE_LABELS)), 4)


def conclusions_view(results: AnalysisResults, code: str) -> None:
    st.subheader("Dlaczego mapa zagrożenia powodziowego nie jest prognozą bieżącą")
    st.markdown(MAP_LIMITATIONS)
    st.subheader(f"Wnioski – scenariusz {SCENARIOS_BY_CODE[code].name}")
    st.markdown("\n".join(f"{i}. {text}" for i, text in enumerate(conclusions(results, code), start=1)))


def main() -> None:
    st.set_page_config(layout="wide", page_title="Zagrożenie powodziowe w dolinie Odry")
    st.title("Ocena przestrzennego zagrożenia powodziowego w wybranych gminach Dolnego Śląska")
    results, _ = load()

    labels = results.municipalities.set_index("teryt")["label"].to_dict()
    st.sidebar.header("Parametry")
    municipality = st.sidebar.selectbox(
        "Gmina", [None, *labels], index=1, format_func=lambda k: WHOLE_AREA if k is None else labels[k]
    )
    code = st.sidebar.selectbox(
        "Scenariusz powodziowy",
        [s.code for s in SCENARIOS],
        index=len(SCENARIOS) - 1,
        format_func=lambda k: SCENARIOS_BY_CODE[k].name,
    )

    explorer, choropleth, comparison, interpretation = st.tabs(
        [
            "1. Eksplorator gminy i scenariusza",
            "2. Kartogram i ranking gmin",
            "3. Mapa porównawcza, animacja i przyrosty",
            "4. Interpretacja i wnioski",
        ]
    )
    with explorer:
        explorer_view(results, municipality, code)
    with choropleth:
        choropleth_view(results, municipality, code)
    with comparison:
        comparison_view(results)
    with interpretation:
        conclusions_view(results, code)


main()
