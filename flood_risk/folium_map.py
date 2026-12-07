from __future__ import annotations

import base64
import io
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cached_property

import folium
import geopandas as gpd
import matplotlib.pyplot as plt
from branca.element import MacroElement
from folium.plugins import Fullscreen
from jinja2 import Template
from PIL import Image

from .analysis import AnalysisResults
from .config import DIFFERENCE_COLOR, LARGER, SCENARIOS, SMALLER, WEB_CRS, WEB_MERCATOR_CRS

SIMPLIFY_TOLERANCE_M = 25

ESRI_BASEMAPS = {
    "Esri – mapa topograficzna": "World_Topo_Map",
    "Esri – jasny podkład": "Canvas/World_Light_Gray_Base",
    "Esri – zdjęcia satelitarne": "World_Imagery",
}

ZONE_STYLES = {
    SMALLER.code: {"fillColor": "#08519c", "color": "#08306b", "weight": 1, "fillOpacity": 0.60},
    LARGER.code: {"fillColor": "#6baed6", "color": "#3182bd", "weight": 1, "fillOpacity": 0.45},
}
DIFFERENCE_STYLE = {"fillColor": DIFFERENCE_COLOR, "color": "#b5381b", "weight": 1, "fillOpacity": 0.72}
MUNICIPALITY_STYLE = {"fillColor": "#ffffff", "fillOpacity": 0.04, "color": "#222222", "weight": 2.0}
HOVER_STYLE = {"fillColor": "#feb24c", "fillOpacity": 0.28, "color": "#bd0026", "weight": 3.2}
SELECTED_STYLE = {"fillColor": "#feb24c", "fillOpacity": 0.12, "color": "#d95f0e", "weight": 3.4}


@dataclass(frozen=True)
class PanMargin:
    factor: float = 0.90
    min_lat: float = 0.24
    min_lon: float = 0.36


DEFAULT_MARGIN = PanMargin()
WIDE_MARGIN = PanMargin(1.50, 0.36, 0.54)


def _for_web(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    result = gdf.copy()
    result["geometry"] = result.geometry.simplify(SIMPLIFY_TOLERANCE_M, preserve_topology=True)
    return result[~result.is_empty].to_crs(WEB_CRS)


class MapLayers:
    def __init__(self, results: AnalysisResults):
        self.results = results

    @cached_property
    def municipalities(self) -> gpd.GeoDataFrame:
        return _for_web(self.results.municipalities[["teryt", "label", "area_km2", "geometry"]])

    @cached_property
    def zones(self) -> dict[str, gpd.GeoDataFrame]:
        return {s.code: _for_web(self.results.dissolve_layers[f"d_dissolved_{s.code}"]) for s in SCENARIOS}

    @cached_property
    def difference(self) -> gpd.GeoDataFrame:
        return _for_web(self.results.difference)

    @cached_property
    def extent(self) -> tuple[float, float, float, float]:
        return tuple(float(value) for value in self.municipalities.total_bounds)

    def bounds(self, gdf: gpd.GeoDataFrame | None = None) -> list[list[float]]:
        minx, miny, maxx, maxy = gdf.total_bounds if gdf is not None else self.extent
        return [[float(miny), float(minx)], [float(maxy), float(maxx)]]

    @cached_property
    def animation_gif(self) -> str:
        minx, miny, maxx, maxy = self.municipalities.to_crs(WEB_MERCATOR_CRS).total_bounds
        height = 5.0
        frames = []
        for scenario in SCENARIOS:
            fig = plt.figure(figsize=(height * (maxx - minx) / (maxy - miny), height), dpi=130)
            ax = fig.add_axes((0, 0, 1, 1))
            self.zones[scenario.code].to_crs(WEB_MERCATOR_CRS).plot(
                ax=ax, color=scenario.color, edgecolor="#08306b", linewidth=0.4, alpha=0.75, aspect=None
            )
            ax.set_xlim(minx, maxx)
            ax.set_ylim(miny, maxy)
            ax.set_axis_off()
            buffer = io.BytesIO()
            fig.savefig(buffer, format="png", transparent=True)
            plt.close(fig)
            frames.append(Image.open(buffer).convert("RGBA"))
        gif = io.BytesIO()
        frames[0].save(
            gif, format="GIF", save_all=True, append_images=frames[1:], duration=1300, loop=0, disposal=2
        )
        return "data:image/gif;base64," + base64.b64encode(gif.getvalue()).decode("ascii")


def _base_map(layers: MapLayers, margin: PanMargin) -> folium.Map:
    minx, miny, maxx, maxy = layers.extent
    pad_lat = max((maxy - miny) * margin.factor, margin.min_lat)
    pad_lon = max((maxx - minx) * margin.factor, margin.min_lon)
    fmap = folium.Map(
        location=[(miny + maxy) / 2, (minx + maxx) / 2],
        zoom_start=10,
        min_zoom=9,
        max_zoom=15,
        zoom_control=False,
        max_bounds=True,
        min_lat=miny - pad_lat,
        max_lat=maxy + pad_lat,
        min_lon=minx - pad_lon,
        max_lon=maxx + pad_lon,
        tiles=None,
    )
    Fullscreen(
        position="topright",
        title="Pełny ekran",
        title_cancel="Zamknij pełny ekran",
        force_separate_button=True,
    ).add_to(fmap)
    for i, (name, service) in enumerate(ESRI_BASEMAPS.items()):
        folium.TileLayer(
            tiles=f"https://server.arcgisonline.com/ArcGIS/rest/services/{service}/MapServer/tile/{{z}}/{{y}}/{{x}}",
            attr="Podkład &copy; Esri",
            name=name,
            overlay=False,
            show=i == 0,
        ).add_to(fmap)
    return fmap


def _vega_chart(label: str, row) -> dict:
    return {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "title": {
            "text": label,
            "subtitle": f"Powierzchnia gminy: {row.area_km2:.1f} km² | "
            f"Przyrost {SMALLER.short_name}→{LARGER.short_name}: {row.increase_km2:+.2f} km²",
            "fontSize": 12,
        },
        "width": 250,
        "height": 95,
        "data": {
            "values": [
                {
                    "Scenariusz": scenario.name,
                    "Powierzchnia_km2": round(getattr(row, f"hazard_{scenario.code}_km2"), 2),
                    "Udzial_proc": round(getattr(row, f"share_{scenario.code}_pct"), 2),
                }
                for scenario in SCENARIOS
            ]
        },
        "mark": {"type": "bar", "cornerRadiusEnd": 3, "color": "#1f4e78"},
        "encoding": {
            "y": {"field": "Scenariusz", "type": "nominal", "sort": None, "title": None},
            "x": {
                "field": "Powierzchnia_km2",
                "type": "quantitative",
                "title": "Powierzchnia zagrożona [km²]",
            },
            "tooltip": [
                {"field": "Scenariusz", "type": "nominal", "title": "Scenariusz"},
                {"field": "Powierzchnia_km2", "type": "quantitative", "title": "Powierzchnia [km²]"},
                {"field": "Udzial_proc", "type": "quantitative", "title": "Udział w gminie [%]"},
            ],
        },
    }


def _add_municipalities(fmap: folium.Map, layers: MapLayers) -> None:
    increase = layers.results.increase.set_index("teryt")
    group = folium.FeatureGroup(name="Granice gmin (kliknij, aby zobaczyć wykres)", show=True)
    for teryt, municipality in layers.municipalities.set_index("teryt").iterrows():
        row = increase.loc[teryt]
        tooltip = (
            f"<b>{municipality.label}</b><br>Powierzchnia gminy: {municipality.area_km2:.2f} km²<br>"
            + "".join(
                f"Zagrożenie {s.short_name}: {row[f'hazard_{s.code}_km2']:.2f} km² "
                f"({row[f'share_{s.code}_pct']:.1f}%)<br>"
                for s in SCENARIOS
            )
            + "<i>Kliknij, aby otworzyć wykres</i>"
        )
        popup = folium.Popup(max_width=410)
        folium.VegaLite(_vega_chart(municipality.label, row), width=370, height=160).add_to(popup)
        layer = folium.GeoJson(
            gpd.GeoSeries([municipality.geometry], crs=WEB_CRS).to_json(),
            style_function=lambda _: MUNICIPALITY_STYLE,
            highlight_function=lambda _: HOVER_STYLE,
            tooltip=folium.Tooltip(tooltip),
        )
        layer.add_child(popup)
        layer.add_to(group)
    group.add_to(fmap)


def build_map(
    layers: MapLayers,
    *,
    scenarios: Iterable[str] = tuple(s.code for s in SCENARIOS),
    municipality: str | None = None,
    show_difference: bool = False,
    animation: bool = False,
    margin: PanMargin = DEFAULT_MARGIN,
) -> folium.Map:
    scenarios = frozenset(scenarios)
    fmap = _base_map(layers, margin)
    for scenario in reversed(SCENARIOS):
        if scenario.code in scenarios and not animation:
            folium.GeoJson(
                layers.zones[scenario.code].to_json(),
                name=f"Zasięg zagrożenia {scenario.name}",
                style_function=lambda _, style=ZONE_STYLES[scenario.code]: style,
            ).add_to(fmap)
    if animation:
        folium.raster_layers.ImageOverlay(
            image=layers.animation_gif,
            bounds=layers.bounds(),
            name=f"Animacja narastania zalewu {SMALLER.short_name} → {LARGER.short_name}",
            opacity=0.75,
            interactive=False,
        ).add_to(fmap)
    if show_difference:
        folium.GeoJson(
            layers.difference.to_json(),
            name=f"Obszary wyłącznie w scenariuszu {LARGER.short_name}",
            style_function=lambda _: DIFFERENCE_STYLE,
        ).add_to(fmap)

    _add_municipalities(fmap, layers)

    selected = layers.municipalities[layers.municipalities["teryt"] == municipality]
    if not selected.empty:
        folium.GeoJson(
            selected.to_json(),
            name=f"Wybrana gmina: {selected['label'].iloc[0]}",
            style_function=lambda _: SELECTED_STYLE,
        ).add_to(fmap)
    bounds = layers.bounds(selected) if not selected.empty else layers.bounds()
    fmap.fit_bounds(bounds)
    FitWhenVisible(bounds).add_to(fmap)

    folium.LayerControl(collapsed=False).add_to(fmap)
    return fmap


class FitWhenVisible(MacroElement):
    _template = Template("""
        {% macro script(this, kwargs) %}
        (function (map, bounds) {
            const container = map.getContainer();
            let fitted = container.clientWidth > 0 && container.clientHeight > 0;
            new ResizeObserver(() => {
                if (container.clientWidth === 0 || container.clientHeight === 0) return;
                map.invalidateSize();
                if (!fitted) {
                    map.fitBounds(bounds);
                    fitted = true;
                }
            }).observe(container);
        })({{ this._parent.get_name() }}, {{ this.bounds|tojson }});
        {% endmacro %}
    """)

    def __init__(self, bounds: list[list[float]]):
        super().__init__()
        self._name = "FitWhenVisible"
        self.bounds = bounds
