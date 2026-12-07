from __future__ import annotations

from .analysis import AnalysisResults, largest_rank_shifts
from .config import LARGER, SCENARIOS_BY_CODE, SMALLER

MAP_LIMITATIONS = """\
1. **Probabilistic, not event-based.** Flood hazard maps (MZP, PGW Wody Polskie, ISOK project,
   Floods Directive 2007/60/EC) show scenarios of exceeding maximum flows (Q10% – once in 10 years,
   Q1% – once in 100 years), not a simulation of a specific past or upcoming flood wave.
2. **Hydraulic model assumptions (1D/2D).** Extents were computed for idealised hydrographs, assumed
   channel and floodplain roughness, intact levees and unobstructed bridges. A real flood depends on
   ice or debris jams, scouring, polder operation and levee failures or overtopping.
3. **No current hydrometeorological data.** The maps are static (updated every 6 years) and ignore
   current water levels, soil saturation, rainfall, snowmelt and reservoir operation.
4. **Limited flood sources.** The layers cover only modelled rivers (here: the Odra, Oława and Widawa);
   they omit pluvial flooding, surface runoff, sewer overload and rising groundwater.
5. **Terrain and land use age.** The model uses the elevation model from the time of mapping and does
   not reflect later embankments, buildings or levee upgrades.
6. **Planning tool, not an operational forecast.** The maps support spatial planning and risk
   management; current warnings come from IMGW-PIB forecasts and crisis management centres.
"""


def conclusions(results: AnalysisResults, code: str = LARGER.code) -> list[str]:
    scenario = SCENARIOS_BY_CODE[code]
    table = results.for_scenario(code)
    top_area = table.loc[table["hazard_km2"].idxmax()]
    top_share = table.loc[table["hazard_share_pct"].idxmax()]
    shifts = largest_rank_shifts(table)
    if shifts.empty:
        shift_text = "Both rankings order the municipalities identically."
    else:
        shift_text = (
            f"The largest shift between the rankings ({shifts['abs_rank_shift'].iloc[0]} positions) "
            f"concerns: {', '.join(shifts['label'])}."
        )
    leader = results.increase.iloc[0]
    return [
        f"**Absolute area vs relative exposure.** In the {scenario.name} scenario the largest hazard "
        f"area is in {top_area.label} ({top_area.hazard_km2:.2f} km²) and the highest share in "
        f"{top_share.label} ({top_share.hazard_share_pct:.2f}%). {shift_text}",
        f"**Sharp increase between scenarios.** Moving from {SMALLER.short_name} to {LARGER.short_name} "
        f"extends the hazard area by {results.increase['increase_km2'].sum():.2f} km²; "
        f"{leader.share_of_total_increase_pct:.0f}% of the increase falls in {leader.label} – land "
        "flooded only by the 100-year flood.",
        "**Limits of extent alone.** `dissolve()` merges fragmented polygons without changing the total "
        "area, but flood extent treats fields, forests and buildings equally – a full risk assessment "
        "needs population and critical infrastructure data.",
    ]
