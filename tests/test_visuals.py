from __future__ import annotations

import base64
import io
import json

import numpy as np
import pytest
from PIL import Image

from flood_risk.charts import save_charts
from flood_risk.config import LARGER, PROJECT_DIR, SCENARIOS, SMALLER, STUDY_AREA_GPKG
from flood_risk.folium_map import MapLayers, build_map


def layer_name(text: str) -> str:
    return json.dumps(text)


def render(results, **options) -> str:
    return build_map(MapLayers(results), **options).get_root().render()


def test_save_charts_writes_png_files(results, tmp_path):
    paths = save_charts(results, tmp_path)
    assert len(paths) == 7
    assert all(path.suffix == ".png" and path.stat().st_size > 0 for path in paths)


def test_map_with_selected_municipality_difference_and_animation(results):
    html = render(results, municipality="0000022", show_difference=True, animation=True)
    assert layer_name("Wybrana gmina: B (gm. wiejska)") in html
    assert layer_name(f"Obszary wyłącznie w scenariuszu {LARGER.short_name}") in html
    assert "data:image/gif;base64," in html
    assert layer_name(f"Zasięg zagrożenia {SMALLER.name}") not in html


def test_map_with_scenarios_and_municipality_popups(results):
    html = render(results)
    for scenario in SCENARIOS:
        assert layer_name(f"Zasięg zagrożenia {scenario.name}") in html
    assert html.count("vega-lite") >= 2


def test_map_refits_when_first_shown_in_hidden_tab(results):
    html = render(results, municipality="0215042")
    assert "new ResizeObserver" in html
    assert html.count(".fitBounds(") == 2


def test_animation_frames_are_aligned_with_map_bounds(results):
    gif = Image.open(io.BytesIO(base64.b64decode(MapLayers(results).animation_gif.split(",")[1])))
    gif.seek(gif.n_frames - 1)
    opaque = np.where(np.array(gif.convert("RGBA"))[..., 3].any(axis=0))[0]
    width = gif.size[0]
    assert opaque.min() <= 0.01 * width
    assert opaque.max() / width == pytest.approx(2 / 3, abs=0.02)


@pytest.mark.skipif(not STUDY_AREA_GPKG.exists(), reason="data/study_area.gpkg is missing")
def test_streamlit_app_runs_for_every_municipality_and_scenario():
    testing = pytest.importorskip("streamlit.testing.v1")
    app = testing.AppTest.from_file(str(PROJECT_DIR / "app.py"), default_timeout=120).run()
    assert not app.exception
    municipalities, scenarios = app.sidebar.selectbox
    for municipality in [None, "0215011", "0215033", "0215042", "0223012"]:
        for scenario in ["10", "1"]:
            municipalities.set_value(municipality)
            scenarios.set_value(scenario)
            app.run()
            assert not app.exception, (municipality, scenario, app.exception)
    app.checkbox[0].uncheck()
    app.checkbox[1].check()
    app.run()
    assert not app.exception
