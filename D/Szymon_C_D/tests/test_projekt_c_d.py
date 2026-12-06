"""Testy jednostkowe weryfikujące poprawność obliczeń przestrzennych dla części C i D."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import projekt_c_d as pcd  # noqa: E402


class TestProjektCD(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.gminy, cls.scenariusze = pcd.wczytaj_dane_wejsciowe(rebuild_gpkg=False)
        cls.przeciecia, cls.tabela_c, cls.ranking = pcd.analiza_czesci_c(cls.gminy, cls.scenariusze)
        (
            cls.tylko_1_bez_10,
            cls.przyrost_gdf,
            cls.przyrost_df,
            cls.dissolve_df,
            cls.warstwy_dissolve,
        ) = pcd.analiza_czesci_d(cls.gminy, cls.scenariusze, cls.przeciecia, cls.tabela_c)

    def test_cztery_unikalne_gminy_i_crs(self) -> None:
        self.assertEqual(len(self.gminy), 4)
        self.assertEqual(self.gminy["JPT_KOD_JE"].nunique(), 4)
        self.assertEqual(self.gminy["gmina_etykieta"].nunique(), 4)
        self.assertEqual(self.gminy.crs.to_epsg(), 2180)
        for gdf in self.scenariusze.values():
            self.assertEqual(gdf.crs.to_epsg(), 2180)
            self.assertTrue(gdf.is_valid.all())

    def test_czesc_c_suma_gmin_rowna_zasiegowi_calkowitemu(self) -> None:
        for scen, gdf_scen in self.scenariusze.items():
            total_scen_km2 = gdf_scen.geometry.union_all().area / 1e6
            sum_gminy_km2 = self.tabela_c.loc[
                self.tabela_c["scenariusz"] == scen, "pow_zagrozona_km2"
            ].sum()
            self.assertAlmostEqual(sum_gminy_km2, total_scen_km2, places=4)

    def test_czesc_c_udzial_procentowy_i_rankingi(self) -> None:
        self.assertTrue((self.tabela_c["udzial_proc"] >= 0).all())
        self.assertTrue((self.tabela_c["udzial_proc"] <= 100).all())

        for scen in [pcd.SCENARIUSZ_10, pcd.SCENARIUSZ_1]:
            sub = self.tabela_c[self.tabela_c["scenariusz"] == scen]
            self.assertEqual(len(sub), 4)
            self.assertEqual(set(sub["ranga_powierzchnia"]), {1, 2, 3, 4})
            self.assertEqual(set(sub["ranga_udzial"]), {1, 2, 3, 4})
            self.assertGreater(sub["abs_zmiana_pozycji"].max(), 0)

    def test_czesc_d_difference_zgodny_z_roznica_powierzchni(self) -> None:
        pow_1 = self.scenariusze[pcd.SCENARIUSZ_1].geometry.union_all().area / 1e6
        pow_10 = self.scenariusze[pcd.SCENARIUSZ_10].geometry.union_all().area / 1e6
        diff_area = self.tylko_1_bez_10["pow_km2"].sum()
        self.assertAlmostEqual(diff_area, pow_1 - pow_10, places=3)
        self.assertAlmostEqual(self.przyrost_df["przyrost_netto_km2"].sum(), pow_1 - pow_10, places=4)
        self.assertAlmostEqual(
            self.przyrost_df["obszar_wylacznie_1_km2"].sum(),
            self.przyrost_df["przyrost_netto_km2"].sum(),
            places=3,
        )

    def test_czesc_d_najwiekszy_przyrost_olawa_wiejska(self) -> None:
        lider = self.przyrost_df.sort_values("przyrost_netto_km2", ascending=False).iloc[0]
        self.assertEqual(lider["JPT_KOD_JE"], "0215042")
        self.assertGreater(lider["przyrost_netto_km2"], 30.0)

    def test_czesc_d_dissolve_redukuje_liczbe_i_zachowuje_powierzchnie(self) -> None:
        for scen in [pcd.SCENARIUSZ_10, pcd.SCENARIUSZ_1]:
            sub = self.dissolve_df[self.dissolve_df["scenariusz"] == scen].set_index("etap")
            self.assertEqual(sub.loc["3_po_dissolve_calosc_multipart", "liczba_geometrii"], 1)
            self.assertEqual(sub.loc["5_po_dissolve_wg_rzeki_NAZWA_MPHP", "liczba_geometrii"], 3)
            self.assertEqual(sub.loc["7_overlay_po_dissolve_wg_gminy", "liczba_geometrii"], 4)
            self.assertLess(
                sub.loc["4_po_dissolve_i_explode_spojne_komponenty", "liczba_geometrii"],
                sub.loc["2_przed_dissolve_po_explode_poligony", "liczba_geometrii"],
            )
            self.assertAlmostEqual(
                sub.loc["1_przed_dissolve_rekordy_przyciete", "laczna_powierzchnia_km2"],
                sub.loc["3_po_dissolve_calosc_multipart", "laczna_powierzchnia_km2"],
                places=4,
            )

    def test_wygenerowane_pliki_wynikowe_istnieja(self) -> None:
        oczekiwane = [
            pcd.WYNIKI / "wyniki.gpkg",
            pcd.WYNIKI / "wyniki_c_d.gpkg",
            pcd.WYNIKI / "c_zagrozenie_w_gminach.csv",
            pcd.WYNIKI / "c_ranking_porownanie.csv",
            pcd.WYNIKI / "d_przyrost_w_gminach.csv",
            pcd.WYNIKI / "d_dissolve_porownanie.csv",
            pcd.WYNIKI / "c_ranking_gmin.png",
            pcd.WYNIKI / "d_roznica_scenariuszy.png",
            pcd.WYNIKI / "d_dissolve_porownanie.png",
        ]
        for sciezka in oczekiwane:
            self.assertTrue(sciezka.exists(), f"Brak pliku wynikowego: {sciezka}")


if __name__ == "__main__":
    unittest.main()
