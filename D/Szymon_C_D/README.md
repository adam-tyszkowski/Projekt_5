# Projekt 5: Ocena przestrzennego zagrożenia powodziowego w wybranych gminach Dolnego Śląska

Projekt realizowany w ramach przedmiotu z analiz przestrzennych w Pythonie.
Repozytorium zawiera gotowe, odtwarzalne rozwiązanie **części A i B** ([projekt_a_b.py](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/projekt_a_b.py)) oraz pełną realizację **części C i D** ([projekt_c_d.py](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/projekt_c_d.py) i [RAPORT_C_D.md](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/RAPORT_C_D.md)).

## Struktura projektu

- [projekt_python_polecenie.pdf](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/projekt_python_polecenie.pdf) – treść zadania projektowego.
- [projekt_a_b.py](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/projekt_a_b.py) – istniejące rozwiązanie części A i B (wczytanie danych PRG i MZP, walidacja i naprawa geometrii, przycięcie `clip()`, obliczenie powierzchni i podstawowe mapy).
- [projekt_c_d.py](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/projekt_c_d.py) – kompletna implementacja części C (pkt 9–12) i D (pkt 13–16).
- [RAPORT_C_D.md](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/RAPORT_C_D.md) – raport wynikowy z tabelami, interpretacją wyników oraz odpowiedzią na pytanie teoretyczne z punktu 16.
- [requirements.txt](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/requirements.txt) – wymagane biblioteki Python.
- [tests/test_projekt_c_d.py](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/tests/test_projekt_c_d.py) – testy jednostkowe (`unittest`) weryfikujące spójność obliczeń geometrycznych i atrybutowych.
- `wyniki/` – wygenerowane wyniki:
  - `wyniki.gpkg` – przycięte do obszaru badań warstwy bazowe w `EPSG:2180` (`gminy`, `zagrozenie_10`, `zagrozenie_1`), umożliwiające natychmiastowe uruchomienie skryptu bez konieczności pobierania 1,8 GB pełnych archiwów krajowych;
  - `wyniki_c_d.gpkg` – warstwy przestrzenne części C i D (`c_overlay_10`, `c_overlay_1`, `d_tylko_1_bez_10`, `d_przyrost_w_gminach`, `d_dissolve_10`, `d_dissolve_1`, `d_dissolve_rzeki_10`, `d_dissolve_rzeki_1`);
  - `c_zagrozenie_w_gminach.csv`, `c_ranking_porownanie.csv`, `d_przyrost_w_gminach.csv`, `d_dissolve_porownanie.csv`;
  - `c_ranking_gmin.png`, `d_roznica_scenariuszy.png`, `d_dissolve_porownanie.png` (oraz mapy z części A/B).

## Uruchomienie

### 1. Szybkie uruchomienie (na przyciętych danych w `wyniki/wyniki.gpkg`)

W środowisku Python posiadającym pakiety z `requirements.txt` (np. Python z OSGeo4W / QGIS lub własne środowisko Conda/venv):

```bash
python projekt_c_d.py
```

### 2. Odtworzenie `wyniki/wyniki.gpkg` z surowych plików SHP

Jeśli w katalogu projektu, `data/raw/` lub w `~/Downloads` znajdują się rozpakowane źródła PRG (`00_jednostki_administracyjne/A03_Granice_gmin.shp`) oraz MZP (`OZP_1`, `OZP_10`):

```bash
python projekt_c_d.py --rebuild-gpkg
```

### 3. Uruchomienie testów jednostkowych

```bash
python -m unittest discover -s tests -v
```

## Źródła danych

- **Mapy zagrożenia powodziowego (MZP)** – PGW Wody Polskie / ISOK (`dane.gov.pl`, zbiór 2178): warstwy `obszar_zagrozenia_pow_rzeki_10.shp` ($Q_{10\%}$) oraz `obszar_zagrozenia_pow_rzeki_1.shp` ($Q_{1\%}$).
- **Państwowy Rejestr Granic (PRG)** – GUGiK (`geoportal.gov.pl`): warstwa `A03_Granice_gmin.shp`.
