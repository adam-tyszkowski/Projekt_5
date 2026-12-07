from __future__ import annotations

from .analysis import AnalysisResults, largest_rank_shifts
from .config import LARGER, SCENARIOS_BY_CODE, SMALLER

MAP_LIMITATIONS = """\
1. **Scenariusz probabilistyczny, a nie konkretne zdarzenie.** Mapy zagrożenia powodziowego (MZP, PGW Wody
   Polskie, projekt ISOK, dyrektywa powodziowa 2007/60/WE) pokazują scenariusze przekroczenia przepływów
   maksymalnych (Q10% – raz na 10 lat, Q1% – raz na 100 lat), a nie symulację konkretnej, minionej lub
   nadchodzącej fali powodziowej.
2. **Założenia modelu hydraulicznego (1D/2D).** Zasięgi wyznaczono dla wyidealizowanych hydrogramów, przyjętej
   szorstkości koryta i terenów zalewowych, szczelnych wałów i drożnych mostów. Przebieg rzeczywistej powodzi
   zależy od zatorów lodowych i z rumoszu, erozji, pracy polderów oraz przerwania lub przelania wałów.
3. **Brak bieżących danych hydrometeorologicznych.** Mapy są statyczne (aktualizowane co 6 lat) i nie
   uwzględniają aktualnych stanów wód, nasycenia gleby, opadów, roztopów ani pracy zbiorników retencyjnych.
4. **Ograniczone źródła zagrożenia.** Warstwy obejmują tylko modelowane rzeki (tu: Odrę, Oławę i Widawę);
   pomijają podtopienia opadowe, spływ powierzchniowy, przeciążenie kanalizacji i podniesienie wód gruntowych.
5. **Aktualność rzeźby terenu i zagospodarowania.** Model korzysta z numerycznego modelu terenu z okresu
   opracowania map i nie odzwierciedla późniejszych nasypów, zabudowy ani modernizacji wałów.
6. **Narzędzie planistyczne, a nie prognoza operacyjna.** Mapy służą planowaniu przestrzennemu i zarządzaniu
   ryzykiem; bieżące ostrzeżenia wydają IMGW-PIB oraz centra zarządzania kryzysowego.
"""


def conclusions(results: AnalysisResults, code: str = LARGER.code) -> list[str]:
    scenario = SCENARIOS_BY_CODE[code]
    table = results.for_scenario(code)
    top_area = table.loc[table["hazard_km2"].idxmax()]
    top_share = table.loc[table["hazard_share_pct"].idxmax()]
    shifts = largest_rank_shifts(table)
    if shifts.empty:
        shift_text = "Kolejność gmin w obu rankingach jest taka sama."
    else:
        shift_text = (
            f"Największa zmiana pozycji między rankingami ({shifts['abs_rank_shift'].iloc[0]} poz.) "
            f"dotyczy: {', '.join(shifts['label'])}."
        )
    leader = results.increase.iloc[0]
    return [
        f"**Powierzchnia bezwzględna a ekspozycja względna.** W scenariuszu {scenario.name} największą "
        f"powierzchnię zagrożoną ma {top_area.label} ({top_area.hazard_km2:.2f} km²), a najwyższy udział – "
        f"{top_share.label} ({top_share.hazard_share_pct:.2f}%). {shift_text}",
        f"**Wyraźny przyrost między scenariuszami.** Przejście ze scenariusza {SMALLER.short_name} do "
        f"{LARGER.short_name} zwiększa powierzchnię zagrożoną o "
        f"{results.increase['increase_km2'].sum():.2f} km²; {leader.share_of_total_increase_pct:.0f}% "
        f"przyrostu przypada na {leader.label} – to tereny zalewane dopiero przy wodzie stuletniej.",
        "**Ograniczenia samego zasięgu.** `dissolve()` scala rozdrobnione poligony bez zmiany łącznej "
        "powierzchni, ale sam zasięg zalewu traktuje jednakowo pola, lasy i zabudowę – pełna ocena ryzyka "
        "wymaga danych o ludności i infrastrukturze krytycznej.",
    ]
