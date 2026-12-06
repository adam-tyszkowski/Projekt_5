"""Część C i D projektu 5: Ocena przestrzennego zagrożenia powodziowego w wybranych gminach Dolnego Śląska.

Realizuje wymagania punktów 9–16 polecenia:
- Część C (9–12): przecięcie stref zagrożenia powodziowego z granicami gmin (overlay),
  obliczenie powierzchni zagrożonej i udziału procentowego w każdej gminie,
  utworzenie rankingów (bezwzględnego i procentowego) oraz wskazanie największych zmian pozycji.
- Część D (13–16): wyznaczenie obszarów występujących wyłącznie w scenariuszu 1% (difference),
  analiza przyrostu powierzchni zagrożonej w gminach, agregacja geometrii (dissolve)
  z porównaniem liczby i powierzchni obiektów oraz wyjaśnienie ograniczeń MZP.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import geopandas as gpd
import pandas as pd


BASE = Path(__file__).parent
WYNIKI = BASE / "wyniki"
CRS_EPSG = 2180

WYBRANE_NAZWY = ["Oława", "Czernica", "Jelcz-Laskowice"]
SCENARIUSZ_10 = "10% (raz na 10 lat)"
SCENARIUSZ_1 = "1% (raz na 100 lat)"

TYPY_GMIN_TERYT = {
    "1": "gm. miejska",
    "2": "gm. wiejska",
    "3": "gm. miejsko-wiejska",
}

WYJASNIENIE_PKT_16 = """\
Dlaczego mapa zagrożenia powodziowego (MZP) nie przedstawia rzeczywistego przebiegu
konkretnej powodzi i nie powinna być traktowana jako prognoza bieżąca:

1. Charakter probabilistyczny, a nie zdarzeniowy:
   MZP (opracowywane przez PGW Wody Polskie w ramach projektu ISOK zgodnie z Dyrektywą
   Powodziową 2007/60/WE i Prawem wodnym) prezentuje statystyczne scenariusze prawdopodobieństwa
   przewyższenia przepływów maksymalnych (np. Q10% – raz na 10 lat, Q1% – raz na 100 lat),
   a nie symulację konkretnej historycznej ani aktualnie nadchodzącej fali wezbraniowej.

2. Założenia i uproszczenia modeli hydraulicznych (1D/2D):
   Zasięgi zalewu wyznaczono dla wyidealizowanych hydrogramów fali, przyjętych współczynników
   szorstkości koryta i doliny oraz przy założeniu określonego stanu infrastruktury (w wariantach
   standardowych przyjmuje się brak przerwania obwałowań oraz drożność obiektów mostowych).
   Rzeczywista powódź zależy od dynamiki zatorów lodowych/rumoszowych, podmyć, pracy polderów
   czy awarii i przelań przez wały w trudnych do przewidzenia miejscach.

3. Brak danych o bieżącej sytuacji hydrometeorologicznej:
   MZP jest dokumentem statycznym (aktualizowanym co 6 lat). Nie uwzględnia aktualnego stanu wód,
   nasycenia gruntu wodą, rozkładu przestrzennego i natężenia bieżących opadów, tempa topnienia
   śniegu ani bieżącego sterowania zbiornikami retencyjnymi i jazami.

4. Ograniczony zakres źródeł powodzi i sieci rzecznej:
   Warstwy zagrożenia dla rzek (obszar_zagrozenia_pow_rzeki_*) obejmują wyłącznie modelowane
   cieki (w analizowanym obszarze: Odrę, Oławę i Widawę). Nie pokazują lokalnych podtopień
   opadowych (powodzi błyskawicznych / flash floods), spływu powierzchniowego poza dolinami
   rzek, przeciążeń kanalizacji deszczowej ani podnoszenia się wód gruntowych.

5. Aktualność rzeźby terenu (NMT) i zagospodarowania:
   Model bazuje na Numerycznym Modelu Terenu z okresu opracowania mapy (wersja 2022) i może
   nie odzwierciedlać późniejszych robót ziemnych, nowych nasypów, zabudowy czy modernizacji wałów.

6. Przeznaczenie planistyczne, a nie operacyjne:
   MZP służą do planowania przestrzennego (MPZP, decyzje o warunkach zabudowy, wyznaczanie
   obszarów szczególnego zagrożenia powodzią) oraz zarządzania ryzykiem. Do bieżącego ostrzegania
   i reagowania kryzysowego służą prognozy i ostrzeżenia hydrologiczne IMGW-PIB oraz komunikaty
   Centrów Zarządzania Kryzysowego.
"""


def dodaj_etykiety_gmin(gminy: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Dodaje jednoznaczne etykiety gmin na podstawie kodu TERYT (`JPT_KOD_JE`).

    W warstwie PRG gmina miejska Oława (0215011) i gmina wiejska Oława (0215042)
    mają identyczną wartość w polu `JPT_NAZWA_` ('Oława'). Rozróżnienie przez
    siódmą cyfrę TERYT zapobiega ich błędnemu połączeniu podczas agregacji.
    """
    gdf = gminy.copy()
    typy = gdf["JPT_KOD_JE"].astype(str).str.strip().str[-1].map(TYPY_GMIN_TERYT).fillna("inna")
    gdf["typ_gminy"] = typy
    gdf["gmina_etykieta"] = gdf["JPT_NAZWA_"].astype(str) + " (" + gdf["typ_gminy"] + ")"
    gdf["pow_gminy_km2"] = gdf.geometry.area / 1e6
    return gdf


def napraw_poligony(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Naprawia błędne geometrie, rozbija kolekcje na pojedyncze poligony i filtruje poligony."""
    out = gdf.copy()
    out["geometry"] = out.geometry.make_valid()
    out = out.explode(index_parts=False).reset_index(drop=True)
    out = out[out.geom_type == "Polygon"].copy()
    return out


def _znajdz_surowe_pliki() -> tuple[Path, Path, Path] | None:
    """Wyszukuje źródłowe pliki SHP lokalnie lub w katalogu Pobrane (Downloads)."""
    kandydaci_baz = [
        BASE,
        BASE / "data" / "raw",
        Path.home() / "Downloads",
    ]
    for root in kandydaci_baz:
        prg = root / "00_jednostki_administracyjne" / "A03_Granice_gmin.shp"
        oz1_opcje = [
            root / "OZP_1" / "obszar_zagrozenia_pow_rzeki_1.shp",
            root / "OZP_1" / "OZP_1" / "obszar_zagrozenia_pow_rzeki_1.shp",
        ]
        oz10_opcje = [
            root / "OZP_10" / "obszar_zagrozenia_pow_rzeki_10.shp",
            root / "OZP_10" / "OZP_10" / "obszar_zagrozenia_pow_rzeki_10.shp",
        ]
        oz1 = next((p for p in oz1_opcje if p.exists()), None)
        oz10 = next((p for p in oz10_opcje if p.exists()), None)
        if prg.exists() and oz1 is not None and oz10 is not None:
            return prg, oz1, oz10
    return None


def wczytaj_dane_wejsciowe(rebuild_gpkg: bool = False) -> tuple[gpd.GeoDataFrame, dict[str, gpd.GeoDataFrame]]:
    """Wczytuje przygotowane warstwy z GeoPackage lub odtwarza je ze źródeł SHP (EPSG:2180)."""
    WYNIKI.mkdir(parents=True, exist_ok=True)
    gpkg_path = WYNIKI / "wyniki.gpkg"

    if gpkg_path.exists() and not rebuild_gpkg:
        try:
            gminy = gpd.read_file(gpkg_path, layer="gminy").to_crs(CRS_EPSG)
            oz10_c = gpd.read_file(gpkg_path, layer="zagrozenie_10").to_crs(CRS_EPSG)
            oz1_c = gpd.read_file(gpkg_path, layer="zagrozenie_1").to_crs(CRS_EPSG)
            if "gmina_etykieta" not in gminy.columns or "pow_gminy_km2" not in gminy.columns:
                gminy = dodaj_etykiety_gmin(gminy)
            return gminy, {SCENARIUSZ_10: oz10_c, SCENARIUSZ_1: oz1_c}
        except Exception:
            pass

    surowe = _znajdz_surowe_pliki()
    if surowe is None:
        raise FileNotFoundError(
            "Nie znaleziono ani kompletnego pliku wyniki/wyniki.gpkg, ani surowych warstw SHP "
            "(00_jednostki_administracyjne, OZP_1, OZP_10)."
        )

    prg_path, oz1_path, oz10_path = surowe
    gminy_all = gpd.read_file(prg_path).to_crs(CRS_EPSG)
    wybrane = gminy_all[gminy_all["JPT_NAZWA_"].isin(WYBRANE_NAZWY)].copy()
    wybrane = dodaj_etykiety_gmin(wybrane).sort_values("JPT_KOD_JE").reset_index(drop=True)

    oz10 = napraw_poligony(gpd.read_file(oz10_path).to_crs(CRS_EPSG))
    oz1 = napraw_poligony(gpd.read_file(oz1_path).to_crs(CRS_EPSG))

    oz10_c = gpd.clip(oz10, wybrane).reset_index(drop=True)
    oz1_c = gpd.clip(oz1, wybrane).reset_index(drop=True)

    wybrane.to_file(gpkg_path, layer="gminy", driver="GPKG")
    oz10_c.to_file(gpkg_path, layer="zagrozenie_10", driver="GPKG")
    oz1_c.to_file(gpkg_path, layer="zagrozenie_1", driver="GPKG")

    return wybrane, {SCENARIUSZ_10: oz10_c, SCENARIUSZ_1: oz1_c}


def analiza_czesci_c(
    gminy: gpd.GeoDataFrame,
    scenariusze: dict[str, gpd.GeoDataFrame],
) -> tuple[dict[str, gpd.GeoDataFrame], pd.DataFrame, pd.DataFrame]:
    """Wykonuje punkty 9–12 części C: overlay(), powierzchnię i udział % oraz rankingi gmin."""
    gminy_bazowe = gminy[["JPT_KOD_JE", "JPT_NAZWA_", "typ_gminy", "gmina_etykieta", "pow_gminy_km2", "geometry"]].copy()
    przeciecia: dict[str, gpd.GeoDataFrame] = {}
    rekordy: list[pd.DataFrame] = []

    for nazwa_scen, gdf_scen in scenariusze.items():
        # Pkt 9: przecięcie stref zagrożenia z poligonami gmin za pomocą overlay()
        ov = gpd.overlay(gdf_scen, gminy_bazowe, how="intersection", keep_geom_type=True)
        ov["pow_fragmentu_km2"] = ov.geometry.area / 1e6
        przeciecia[nazwa_scen] = ov

        # Eliminacja ewentualnego nakładania poligonów w obrębie jednej gminy przed sumowaniem
        ov_gmina = ov.dissolve(by="JPT_KOD_JE", as_index=False)
        ov_gmina["pow_zagrozona_km2"] = ov_gmina.geometry.area / 1e6

        tabela_scen = gminy_bazowe.drop(columns=["geometry"]).merge(
            ov_gmina[["JPT_KOD_JE", "pow_zagrozona_km2"]],
            on="JPT_KOD_JE",
            how="left",
        )
        tabela_scen["pow_zagrozona_km2"] = tabela_scen["pow_zagrozona_km2"].fillna(0.0)
        tabela_scen["pow_zagrozona_ha"] = tabela_scen["pow_zagrozona_km2"] * 100.0
        tabela_scen["udzial_proc"] = tabela_scen["pow_zagrozona_km2"] / tabela_scen["pow_gminy_km2"] * 100.0
        tabela_scen["scenariusz"] = nazwa_scen

        # Pkt 11: ranking wg bezwzględnej powierzchni zagrożenia oraz wg udziału procentowego
        tabela_scen["ranga_powierzchnia"] = (
            tabela_scen["pow_zagrozona_km2"].rank(ascending=False, method="min").astype(int)
        )
        tabela_scen["ranga_udzial"] = (
            tabela_scen["udzial_proc"].rank(ascending=False, method="min").astype(int)
        )

        # Pkt 12: różnica pozycji (dodatnia = gmina wypada wyżej w rankingu udziałowym niż powierzchniowym)
        tabela_scen["zmiana_pozycji"] = tabela_scen["ranga_powierzchnia"] - tabela_scen["ranga_udzial"]
        tabela_scen["abs_zmiana_pozycji"] = tabela_scen["zmiana_pozycji"].abs()
        rekordy.append(tabela_scen)

    tabela_c = pd.concat(rekordy, ignore_index=True)
    kolumny_porzadek = [
        "scenariusz",
        "JPT_KOD_JE",
        "JPT_NAZWA_",
        "typ_gminy",
        "gmina_etykieta",
        "pow_gminy_km2",
        "pow_zagrozona_km2",
        "pow_zagrozona_ha",
        "udzial_proc",
        "ranga_powierzchnia",
        "ranga_udzial",
        "zmiana_pozycji",
        "abs_zmiana_pozycji",
    ]
    tabela_c = tabela_c[kolumny_porzadek].sort_values(["scenariusz", "ranga_powierzchnia"]).reset_index(drop=True)

    ranking_porownanie = tabela_c[
        [
            "scenariusz",
            "JPT_KOD_JE",
            "gmina_etykieta",
            "pow_gminy_km2",
            "pow_zagrozona_km2",
            "udzial_proc",
            "ranga_powierzchnia",
            "ranga_udzial",
            "zmiana_pozycji",
            "abs_zmiana_pozycji",
        ]
    ].copy()

    return przeciecia, tabela_c, ranking_porownanie


def analiza_czesci_d(
    gminy: gpd.GeoDataFrame,
    scenariusze: dict[str, gpd.GeoDataFrame],
    przeciecia: dict[str, gpd.GeoDataFrame],
    tabela_c: pd.DataFrame,
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, pd.DataFrame, pd.DataFrame, dict[str, gpd.GeoDataFrame]]:
    """Wykonuje punkty 13–15 części D: difference(), przyrost w gminach oraz dissolve()."""
    oz10_c = scenariusze[SCENARIUSZ_10]
    oz1_c = scenariusze[SCENARIUSZ_1]

    # Pkt 13: obszary występujące wyłącznie w scenariuszu 1% za pomocą difference()
    strefa_1_scalona = oz1_c.dissolve().reset_index(drop=True)
    strefa_10_scalona = oz10_c.dissolve().reset_index(drop=True)

    roznica_geom = strefa_1_scalona.geometry.difference(strefa_10_scalona.geometry)
    tylko_1_bez_10 = gpd.GeoDataFrame(
        {"opis": ["Obszar wyłącznie w scenariuszu 1% (1% \\ 10%)"]},
        geometry=roznica_geom,
        crs=CRS_EPSG,
    )
    tylko_1_bez_10 = napraw_poligony(tylko_1_bez_10)
    tylko_1_bez_10["pow_km2"] = tylko_1_bez_10.geometry.area / 1e6

    # Kontrola inkluzji 10% w 1%
    poza_1 = strefa_10_scalona.geometry.difference(strefa_1_scalona.geometry)
    pow_poza_1_km2 = float(poza_1.area.sum() / 1e6)

    # Pkt 14: przecięcie różnicy 1% \ 10% z gminami oraz zestawienie przyrostu
    gminy_bazowe = gminy[["JPT_KOD_JE", "JPT_NAZWA_", "typ_gminy", "gmina_etykieta", "pow_gminy_km2", "geometry"]].copy()
    przyrost_ov = gpd.overlay(
        tylko_1_bez_10[["opis", "geometry"]],
        gminy_bazowe,
        how="intersection",
        keep_geom_type=True,
    )
    przyrost_gmina_geom = przyrost_ov.dissolve(by="JPT_KOD_JE", as_index=False)
    przyrost_gmina_geom["obszar_wylacznie_1_km2"] = przyrost_gmina_geom.geometry.area / 1e6

    t10 = tabela_c[tabela_c["scenariusz"] == SCENARIUSZ_10][
        ["JPT_KOD_JE", "gmina_etykieta", "pow_gminy_km2", "pow_zagrozona_km2", "udzial_proc"]
    ].rename(columns={"pow_zagrozona_km2": "pow_10_km2", "udzial_proc": "udzial_10_proc"})

    t1 = tabela_c[tabela_c["scenariusz"] == SCENARIUSZ_1][
        ["JPT_KOD_JE", "pow_zagrozona_km2", "udzial_proc"]
    ].rename(columns={"pow_zagrozona_km2": "pow_1_km2", "udzial_proc": "udzial_1_proc"})

    przyrost_df = t10.merge(t1, on="JPT_KOD_JE").merge(
        przyrost_gmina_geom[["JPT_KOD_JE", "obszar_wylacznie_1_km2"]],
        on="JPT_KOD_JE",
        how="left",
    )
    przyrost_df["obszar_wylacznie_1_km2"] = przyrost_df["obszar_wylacznie_1_km2"].fillna(0.0)
    przyrost_df["przyrost_netto_km2"] = przyrost_df["pow_1_km2"] - przyrost_df["pow_10_km2"]
    przyrost_df["przyrost_wzgledny_proc"] = (
        przyrost_df["przyrost_netto_km2"] / przyrost_df["pow_10_km2"].replace(0, pd.NA) * 100.0
    )
    przyrost_df["przyrost_udzialu_pp"] = przyrost_df["udzial_1_proc"] - przyrost_df["udzial_10_proc"]
    calkowity_przyrost = przyrost_df["przyrost_netto_km2"].sum()
    przyrost_df["udzial_w_calym_przyroscie_proc"] = (
        przyrost_df["przyrost_netto_km2"] / calkowity_przyrost * 100.0 if calkowity_przyrost > 0 else 0.0
    )
    przyrost_df["pow_10_wystajaca_poza_1_km2"] = pow_poza_1_km2
    przyrost_df = przyrost_df.sort_values("przyrost_netto_km2", ascending=False).reset_index(drop=True)

    # Warstwa przestrzenna przyrostu w gminach
    przyrost_gdf = gminy_bazowe.merge(
        przyrost_df.drop(columns=["gmina_etykieta", "pow_gminy_km2"]),
        on="JPT_KOD_JE",
        how="left",
    )

    # Pkt 15: łączenie fragmentów za pomocą dissolve() i porównanie liczby oraz powierzchni geometrii
    wiersze_dissolve: list[dict[str, object]] = []
    warstwy_dissolve: dict[str, gpd.GeoDataFrame] = {}

    for nazwa_scen, gdf_scen in [(SCENARIUSZ_10, oz10_c), (SCENARIUSZ_1, oz1_c)]:
        kod = "10" if nazwa_scen == SCENARIUSZ_10 else "1"
        gdf_exp = gdf_scen.explode(index_parts=False).reset_index(drop=True)
        dis_all = gdf_scen.dissolve().reset_index(drop=True)
        dis_all_exp = dis_all.explode(index_parts=False).reset_index(drop=True)
        dis_rzeki = gdf_scen.dissolve(by="NAZWA_MPHP", as_index=False)
        ov_scen = przeciecia[nazwa_scen]
        ov_dis_gminy = ov_scen.dissolve(by="JPT_KOD_JE", as_index=False)

        warstwy_dissolve[f"d_dissolve_{kod}"] = dis_all
        warstwy_dissolve[f"d_dissolve_rzeki_{kod}"] = dis_rzeki

        etapy = [
            ("1_przed_dissolve_rekordy_przyciete", gdf_scen),
            ("2_przed_dissolve_po_explode_poligony", gdf_exp),
            ("3_po_dissolve_calosc_multipart", dis_all),
            ("4_po_dissolve_i_explode_spojne_komponenty", dis_all_exp),
            ("5_po_dissolve_wg_rzeki_NAZWA_MPHP", dis_rzeki),
            ("6_overlay_gminy_przed_dissolve", ov_scen),
            ("7_overlay_po_dissolve_wg_gminy", ov_dis_gminy),
        ]
        for nazwa_etapu, warstwa in etapy:
            pow_km2 = warstwa.geometry.area / 1e6
            wiersze_dissolve.append(
                {
                    "scenariusz": nazwa_scen,
                    "etap": nazwa_etapu,
                    "liczba_geometrii": int(len(warstwa)),
                    "typy_geometrii": ", ".join(sorted(warstwa.geom_type.unique())),
                    "laczna_powierzchnia_km2": float(pow_km2.sum()),
                    "srednia_pow_geometrii_km2": float(pow_km2.mean()),
                    "maks_pow_geometrii_km2": float(pow_km2.max()),
                }
            )

    dissolve_df = pd.DataFrame(wiersze_dissolve)
    return tylko_1_bez_10, przyrost_gdf, przyrost_df, dissolve_df, warstwy_dissolve


def generuj_wykresy_c_d(
    gminy: gpd.GeoDataFrame,
    scenariusze: dict[str, gpd.GeoDataFrame],
    tabela_c: pd.DataFrame,
    tylko_1_bez_10: gpd.GeoDataFrame,
    przyrost_df: pd.DataFrame,
    dissolve_df: pd.DataFrame,
) -> None:
    """Tworzy przejrzyste wykresy i mapy wynikowe dla części C i D w katalogu `wyniki/`."""
    plt.rcParams["axes.edgecolor"] = "#cccccc"
    plt.rcParams["axes.linewidth"] = 0.8

    # 1. Wykres rankingów (Część C, pkt 11-12)
    fig, axes = plt.subplots(2, 2, figsize=(13, 8), constrained_layout=True)
    for row_idx, scen in enumerate([SCENARIUSZ_10, SCENARIUSZ_1]):
        df_s = tabela_c[tabela_c["scenariusz"] == scen]

        df_pow = df_s.sort_values("pow_zagrozona_km2", ascending=True)
        ax_l = axes[row_idx, 0]
        bars_l = ax_l.barh(df_pow["gmina_etykieta"], df_pow["pow_zagrozona_km2"], color="#1f4e78")
        ax_l.set_title(f"{scen} – bezwzględna powierzchnia zagrożona [km²]", fontsize=10, fontweight="bold")
        ax_l.set_xlabel("Powierzchnia zagrożona [km²]")
        ax_l.set_xlim(0, df_pow["pow_zagrozona_km2"].max() * 1.38)
        for bar, (_, r) in zip(bars_l, df_pow.iterrows()):
            ax_l.text(
                bar.get_width() + df_pow["pow_zagrozona_km2"].max() * 0.02,
                bar.get_y() + bar.get_height() / 2,
                f"#{r['ranga_powierzchnia']}  {r['pow_zagrozona_km2']:.2f} km²",
                va="center",
                fontsize=9,
            )

        df_udz = df_s.sort_values("udzial_proc", ascending=True)
        ax_r = axes[row_idx, 1]
        bars_r = ax_r.barh(df_udz["gmina_etykieta"], df_udz["udzial_proc"], color="#2e8b57")
        ax_r.set_title(f"{scen} – udział powierzchni zagrożonej w gminie [%]", fontsize=10, fontweight="bold")
        ax_r.set_xlabel("Udział w powierzchni gminy [%]")
        ax_r.set_xlim(0, df_udz["udzial_proc"].max() * 1.45)
        for bar, (_, r) in zip(bars_r, df_udz.iterrows()):
            zm = int(r["zmiana_pozycji"])
            zm_txt = f" ({zm:+d} poz.)" if zm != 0 else " (bez zmian)"
            ax_r.text(
                bar.get_width() + df_udz["udzial_proc"].max() * 0.02,
                bar.get_y() + bar.get_height() / 2,
                f"#{r['ranga_udzial']}  {r['udzial_proc']:.2f}%{zm_txt}",
                va="center",
                fontsize=9,
            )

    fig.suptitle("Część C: Porównanie rankingów gmin (powierzchnia bezwzględna vs udział procentowy)", fontsize=12, fontweight="bold")
    fig.savefig(WYNIKI / "c_ranking_gmin.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # 2. Mapa różnicy scenariuszy (difference) + przyrost w gminach (Część D, pkt 13-14)
    fig, (ax_map, ax_bar) = plt.subplots(1, 2, figsize=(14, 7), gridspec_kw={"width_ratios": [1.15, 1.0]}, constrained_layout=True)

    gminy.plot(ax=ax_map, facecolor="#f8f9fa", edgecolor="#222222", linewidth=1.0)
    scenariusze[SCENARIUSZ_10].plot(ax=ax_map, color="#1d3557", alpha=0.85)
    tylko_1_bez_10.plot(ax=ax_map, color="#e76f51", alpha=0.85)
    gminy.plot(ax=ax_map, facecolor="none", edgecolor="#222222", linewidth=1.1)

    for _, r in gminy.iterrows():
        pt = r.geometry.representative_point()
        etyk = r["gmina_etykieta"].replace(" (", "\n(")
        ax_map.annotate(
            etyk,
            (pt.x, pt.y),
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#888888", alpha=0.85),
        )

    leg_patches = [
        mpatches.Patch(color="#1d3557", label="Zasięg 10% (raz na 10 lat)"),
        mpatches.Patch(color="#e76f51", label="Wyłącznie 1% (1% \\ 10%, difference)"),
    ]
    ax_map.legend(handles=leg_patches, loc="lower left", frameon=True, fontsize=9)
    ax_map.set_title("Obszary występujące wyłącznie w scenariuszu 1%", fontsize=11, fontweight="bold")
    ax_map.set_axis_off()

    df_p = przyrost_df.sort_values("przyrost_netto_km2", ascending=True)
    bars_p = ax_bar.barh(df_p["gmina_etykieta"], df_p["przyrost_netto_km2"], color="#e76f51")
    ax_bar.set_title("Przyrost powierzchni zagrożonej między 10% a 1%", fontsize=11, fontweight="bold")
    ax_bar.set_xlabel("Przyrost powierzchni zagrożonej [km²]")
    ax_bar.set_xlim(0, df_p["przyrost_netto_km2"].max() * 1.58)
    for bar, (_, r) in zip(bars_p, df_p.iterrows()):
        ax_bar.text(
            bar.get_width() + df_p["przyrost_netto_km2"].max() * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"+{r['przyrost_netto_km2']:.2f} km² (+{r['przyrost_wzgledny_proc']:.1f}% | +{r['przyrost_udzialu_pp']:.2f} p.p.)",
            va="center",
            fontsize=8.5,
        )

    fig.suptitle("Część D: Różnica zasięgów 1% \\ 10% oraz przyrost zagrożenia w gminach", fontsize=12, fontweight="bold")
    fig.savefig(WYNIKI / "d_roznica_scenariuszy.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # 3. Wykres porównania liczby geometrii przed i po dissolve() (Część D, pkt 15)
    wybrane_etapy = [
        "1_przed_dissolve_rekordy_przyciete",
        "2_przed_dissolve_po_explode_poligony",
        "4_po_dissolve_i_explode_spojne_komponenty",
        "5_po_dissolve_wg_rzeki_NAZWA_MPHP",
        "3_po_dissolve_calosc_multipart",
    ]
    etykiety_osi = {
        "1_przed_dissolve_rekordy_przyciete": "Przed dissolve\n(rekordy)",
        "2_przed_dissolve_po_explode_poligony": "Przed dissolve\n(po explode)",
        "4_po_dissolve_i_explode_spojne_komponenty": "Po dissolve+explode\n(spójne komponenty)",
        "5_po_dissolve_wg_rzeki_NAZWA_MPHP": "Po dissolve\n(wg rzeki)",
        "3_po_dissolve_calosc_multipart": "Po dissolve\n(całość=1)",
    }
    sub = dissolve_df[dissolve_df["etap"].isin(wybrane_etapy)].copy()
    piv = sub.pivot(index="etap", columns="scenariusz", values="liczba_geometrii").loc[wybrane_etapy]

    fig, ax = plt.subplots(figsize=(10, 5.2), constrained_layout=True)
    x = range(len(wybrane_etapy))
    width = 0.36
    b10 = ax.bar([i - width / 2 for i in x], piv[SCENARIUSZ_10], width=width, color="#1d3557", label=SCENARIUSZ_10)
    b1 = ax.bar([i + width / 2 for i in x], piv[SCENARIUSZ_1], width=width, color="#457b9d", label=SCENARIUSZ_1)
    for bars in (b10, b1):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.5, f"{int(h)}", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels([etykiety_osi[e] for e in wybrane_etapy], fontsize=9)
    ax.set_ylabel("Liczba geometrii / obiektów")
    ax.set_ylim(0, piv.max().max() * 1.18)
    ax.set_title("Część D (pkt 15): Liczba geometrii przed i po agregacji dissolve()", fontsize=11, fontweight="bold")
    ax.legend()
    fig.savefig(WYNIKI / "d_dissolve_porownanie.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def zapisz_wyniki(
    przeciecia: dict[str, gpd.GeoDataFrame],
    tabela_c: pd.DataFrame,
    ranking_porownanie: pd.DataFrame,
    tylko_1_bez_10: gpd.GeoDataFrame,
    przyrost_gdf: gpd.GeoDataFrame,
    przyrost_df: pd.DataFrame,
    dissolve_df: pd.DataFrame,
    warstwy_dissolve: dict[str, gpd.GeoDataFrame],
) -> None:
    """Zapisuje tabele CSV oraz warstwy przestrzenne GeoPackage do katalogu `wyniki/`."""
    WYNIKI.mkdir(parents=True, exist_ok=True)
    tabela_c.round(4).to_csv(WYNIKI / "c_zagrozenie_w_gminach.csv", index=False, encoding="utf-8-sig")
    ranking_porownanie.round(4).to_csv(WYNIKI / "c_ranking_porownanie.csv", index=False, encoding="utf-8-sig")
    przyrost_df.round(4).to_csv(WYNIKI / "d_przyrost_w_gminach.csv", index=False, encoding="utf-8-sig")
    dissolve_df.round(6).to_csv(WYNIKI / "d_dissolve_porownanie.csv", index=False, encoding="utf-8-sig")

    gpkg_cd = WYNIKI / "wyniki_c_d.gpkg"
    if gpkg_cd.exists():
        gpkg_cd.unlink()

    przeciecia[SCENARIUSZ_10].to_file(gpkg_cd, layer="c_overlay_10", driver="GPKG")
    przeciecia[SCENARIUSZ_1].to_file(gpkg_cd, layer="c_overlay_1", driver="GPKG")
    tylko_1_bez_10.to_file(gpkg_cd, layer="d_tylko_1_bez_10", driver="GPKG")
    przyrost_gdf.to_file(gpkg_cd, layer="d_przyrost_w_gminach", driver="GPKG")
    for layer_name, gdf in warstwy_dissolve.items():
        gdf.to_file(gpkg_cd, layer=layer_name, driver="GPKG")


def uruchom_analize(rebuild_gpkg: bool = False) -> dict[str, object]:
    """Uruchamia pełny potok obliczeniowy części C i D oraz wypisuje podsumowanie."""
    gminy, scenariusze = wczytaj_dane_wejsciowe(rebuild_gpkg=rebuild_gpkg)
    przeciecia, tabela_c, ranking_porownanie = analiza_czesci_c(gminy, scenariusze)
    tylko_1_bez_10, przyrost_gdf, przyrost_df, dissolve_df, warstwy_dissolve = analiza_czesci_d(
        gminy, scenariusze, przeciecia, tabela_c
    )

    zapisz_wyniki(
        przeciecia,
        tabela_c,
        ranking_porownanie,
        tylko_1_bez_10,
        przyrost_gdf,
        przyrost_df,
        dissolve_df,
        warstwy_dissolve,
    )
    generuj_wykresy_c_d(gminy, scenariusze, tabela_c, tylko_1_bez_10, przyrost_df, dissolve_df)

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 140)

    print("=== CZĘŚĆ C: ZAGROŻENIE POWODZIOWE W GMINACH (PKT 9–12) ===")
    print(ranking_porownanie.round(3).to_string(index=False))

    for scen in [SCENARIUSZ_10, SCENARIUSZ_1]:
        sub = ranking_porownanie[ranking_porownanie["scenariusz"] == scen]
        maks_zm = sub["abs_zmiana_pozycji"].max()
        najwieksze = sub[sub["abs_zmiana_pozycji"] == maks_zm]["gmina_etykieta"].tolist()
        print(f"Największa zmiana pozycji w scenariuszu {scen} ({maks_zm} poz.): {', '.join(najwieksze)}")

    print("\n=== CZĘŚĆ D: ROZSZERZONA ANALIZA PRZESTRZENNA (PKT 13–16) ===")
    print(f"Powierzchnia wyłącznie w scenariuszu 1% (1% \\ 10%): {tylko_1_bez_10['pow_km2'].sum():.4f} km²")
    print(f"Liczba poligonów różnicy 1% \\ 10%: {len(tylko_1_bez_10)}")
    print("\nPrzyrost powierzchni zagrożonej w gminach (10% -> 1%):")
    print(
        przyrost_df[
            [
                "gmina_etykieta",
                "pow_10_km2",
                "pow_1_km2",
                "przyrost_netto_km2",
                "przyrost_wzgledny_proc",
                "przyrost_udzialu_pp",
                "udzial_w_calym_przyroscie_proc",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )
    print("\nPorównanie geometrii przed i po dissolve() (pkt 15):")
    print(dissolve_df.round(4).to_string(index=False))
    print("\n=== PKT 16: OGRANICZENIA MAP ZAGROŻENIA POWODZIOWEGO ===")
    print(WYJASNIENIE_PKT_16)

    return {
        "gminy": gminy,
        "scenariusze": scenariusze,
        "przeciecia": przeciecia,
        "tabela_c": tabela_c,
        "ranking_porownanie": ranking_porownanie,
        "tylko_1_bez_10": tylko_1_bez_10,
        "przyrost_gdf": przyrost_gdf,
        "przyrost_df": przyrost_df,
        "dissolve_df": dissolve_df,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Uruchom analizę części C i D projektu powodziowego.")
    parser.add_argument(
        "--rebuild-gpkg",
        action="store_true",
        help="Wymuś ponowne wygenerowanie wyniki/wyniki.gpkg z surowych plików SHP.",
    )
    args = parser.parse_args()
    uruchom_analize(rebuild_gpkg=args.rebuild_gpkg)


if __name__ == "__main__":
    main()
