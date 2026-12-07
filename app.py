from __future__ import annotations

import matplotlib.pyplot as plt
import streamlit as st

from flood_risk.analysis import AnalysisResults, run_analysis
from flood_risk.charts import ranking_chart, share_choropleth
from flood_risk.config import LARGER, M2_PER_KM2, SCENARIOS, SCENARIOS_BY_CODE, SMALLER
from flood_risk.data import load_study_area
from flood_risk.folium_map import DEFAULT_MARGIN, WIDE_MARGIN, MapLayers, build_map
from flood_risk.texts import MAP_LIMITATIONS, conclusions

WHOLE_AREA = "All municipalities (whole area)"


@st.cache_resource(show_spinner="Running the analysis…")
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


def explorer_view(results: AnalysisResults, municipality: str | None, code: str) -> None:
    table = results.for_scenario(code)
    scenario = SCENARIOS_BY_CODE[code]
    if municipality is None:
        area = table["area_km2"].sum()
        hazard = table["hazard_km2"].sum()
        increase = results.increase["increase_km2"].sum()
        rank_area = rank_share = f"Whole area ({len(table)} municipalities)"
    else:
        row = table.set_index("teryt").loc[municipality]
        area, hazard = row["area_km2"], row["hazard_km2"]
        increase = results.increase.set_index("teryt").loc[municipality, "increase_km2"]
        rank_area = f"Rank #{row['rank_area']} / {len(table)}"
        rank_share = f"Rank #{row['rank_share']} / {len(table)}"

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Area of the unit", f"{area:.2f} km²")
    col2.metric(f"Hazard area ({scenario.short_name})", f"{hazard:.2f} km²", rank_area, delta_color="off")
    col3.metric("Hazard share", f"{hazard / area * 100:.2f}%", rank_share, delta_color="off")
    col4.metric(f"Increase {SMALLER.short_name} → {LARGER.short_name}", f"{increase:+.2f} km²")

    map_column, info_column = st.columns([1.45, 1.0])
    with map_column:
        st.iframe(map_html(municipality, (code,), False, False, False), height=470)
    with info_column:
        st.subheader("Scenario comparison")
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
        st.dataframe(comparison.round(2), hide_index=True)

        st.subheader("Hazard area by river [km²]")
        intersection = results.intersections[code]
        if municipality is not None:
            intersection = intersection[intersection["teryt"] == municipality]
        rivers = intersection.dissolve(by="NAZWA_MPHP", dropna=False).area / M2_PER_KM2
        st.dataframe(rivers.rename("area_km2").sort_values(ascending=False).round(3))


def choropleth_view(results: AnalysisResults, municipality: str | None, code: str) -> None:
    left, right = st.columns(2)
    with left:
        st.subheader("Hazard share choropleth")
        show_figure(share_choropleth(results, code, highlighted=municipality))
    with right:
        st.subheader("Municipality ranking by hazard area")
        show_figure(ranking_chart(results, code, highlighted=municipality))

    st.subheader("Ranking comparison")
    st.dataframe(results.for_scenario(code).round(3), hide_index=True)
    st.subheader("Scenario extent in the whole area")
    st.dataframe(results.coverage.round(3), hide_index=True)


def comparison_view(results: AnalysisResults) -> None:
    animation = st.checkbox(
        f"Show the flood growth animation ({SMALLER.short_name} → {LARGER.short_name}) on the map", value=True
    )
    difference = st.checkbox(f"Highlight areas found only in the {LARGER.short_name} scenario", value=False)
    all_scenarios = tuple(s.code for s in SCENARIOS)
    st.iframe(map_html(None, all_scenarios, difference, animation, True), height=560)

    left, right = st.columns(2)
    with left:
        st.subheader("Hazard increase by municipality")
        st.dataframe(results.increase.round(3), hide_index=True)
    with right:
        st.subheader("Number of geometries before and after dissolve()")
        st.dataframe(results.dissolve.round(4), hide_index=True)


def conclusions_view(results: AnalysisResults, code: str) -> None:
    st.subheader("Why a flood hazard map is not a current forecast")
    st.markdown(MAP_LIMITATIONS)
    st.subheader(f"Conclusions ({SCENARIOS_BY_CODE[code].name} scenario)")
    st.markdown("\n".join(f"{i}. {text}" for i, text in enumerate(conclusions(results, code), start=1)))


def main() -> None:
    st.set_page_config(layout="wide", page_title="Flood hazard in the Odra valley")
    st.title("Spatial assessment of flood hazard in selected Lower Silesian municipalities")
    results, _ = load()

    labels = results.municipalities.set_index("teryt")["label"].to_dict()
    st.sidebar.header("Parameters")
    municipality = st.sidebar.selectbox(
        "Municipality", [None, *labels], index=1, format_func=lambda k: WHOLE_AREA if k is None else labels[k]
    )
    code = st.sidebar.selectbox(
        "Flood scenario",
        [s.code for s in SCENARIOS],
        index=len(SCENARIOS) - 1,
        format_func=lambda k: SCENARIOS_BY_CODE[k].name,
    )

    explorer, choropleth, comparison, interpretation = st.tabs(
        [
            "1. Municipality and scenario explorer",
            "2. Choropleth and ranking",
            "3. Comparison map, animation and increase",
            "4. Interpretation and conclusions",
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
