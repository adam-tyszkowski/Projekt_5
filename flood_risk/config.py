from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
RESULTS_DIR = PROJECT_DIR / "results"
STUDY_AREA_GPKG = DATA_DIR / "study_area.gpkg"

MUNICIPALITIES_ARCHIVE = PROJECT_DIR / "00_jednostki_administracyjne.zip"
MUNICIPALITIES_SHP = "A03_Granice_gmin.shp"

METRIC_CRS = 2180
WEB_CRS = 4326
WEB_MERCATOR_CRS = 3857
M2_PER_KM2 = 1e6

MUNICIPALITY_CODES: tuple[str, ...] = ("0215011", "0215033", "0215042", "0223012")
MUNICIPALITY_TYPES = {"1": "gm. miejska", "2": "gm. wiejska", "3": "gm. miejsko-wiejska"}


@dataclass(frozen=True)
class Scenario:
    code: str
    name: str
    color: str
    archive: Path
    shapefile: str

    @property
    def short_name(self) -> str:
        return self.name.split()[0]


SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        code="10",
        name="10% (raz na 10 lat)",
        color="#1d3557",
        archive=PROJECT_DIR / "OZP_10.zip",
        shapefile="OZP_10/obszar_zagrozenia_pow_rzeki_10.shp",
    ),
    Scenario(
        code="1",
        name="1% (raz na 100 lat)",
        color="#2b8cbe",
        archive=PROJECT_DIR / "OZP_1.zip",
        shapefile="OZP_1/obszar_zagrozenia_pow_rzeki_1.shp",
    ),
)
SCENARIOS_BY_CODE = {scenario.code: scenario for scenario in SCENARIOS}
SMALLER, LARGER = SCENARIOS[0], SCENARIOS[-1]

DIFFERENCE_COLOR = "#e76f51"
HIGHLIGHT_COLOR = "#e6550d"
BAR_COLOR = "#1f4e78"
