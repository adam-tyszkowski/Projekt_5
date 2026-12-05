import geopandas as gpd
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt

BASE = Path(__file__).parent
gminy = gpd.read_file(BASE / "00_jednostki_administracyjne" / "A03_Granice_gmin.shp")
gminy = gpd.read_file(BASE / "00_jednostki_administracyjne/A03_Granice_gmin.shp")
print(f"Przykładowe dane wektorowe gmin:\n {gminy.head(10)}")
zagrozenia_powodziowe_10 = gpd.read_file(BASE / "OZP_10/obszar_zagrozenia_pow_rzeki_10.shp")
print(f"Obszary zagrożenia powodziowego dla rzek, na których prawdopodobieństwo wystąpienia powodzi rzecznej jest wysokie i wynosi 10% (raz na 10 lat):\n {zagrozenia_powodziowe_10.head(10)}")
zagrozenia_powodziowe_1 = gpd.read_file(BASE / "OZP_1/obszar_zagrozenia_pow_rzeki_1.shp")
print(f"Obszary zagrożenia powodziowego dla rzek, na których prawdopodobieństwo wystąpienia powodzi rzecznej jest średnie i wynosi 1% (raz na 100 lat):\n {zagrozenia_powodziowe_1.head(10)}")
#rysowanie poligonów gmin i obszarów zagrożenia powodziowego
BASE = Path(__file__).parent
WYNIKI = BASE / "wyniki"
WYNIKI.mkdir(exist_ok=True)
gminy.plot()
dolnoslaskie = gminy[gminy["JPT_KOD_JE"].str.startswith("02")]
fig, ax = plt.subplots(figsize=(10, 10))
dolnoslaskie.plot(ax=ax, facecolor="none", edgecolor="black", linewidth=0.5)
ax.set_title("Gminy województwa dolnośląskiego")
ax.set_axis_off()
fig.savefig(WYNIKI / "gminy_dolnoslaskie.png", dpi=200, bbox_inches="tight")
#plt.show()

BASE = Path(__file__).parent
WYNIKI = BASE / "wyniki"
WYNIKI.mkdir(exist_ok=True)

# wczytanie
gminy = gpd.read_file(BASE / "00_jednostki_administracyjne" / "A03_Granice_gmin.shp")
oz1   = gpd.read_file(BASE / "OZP_1"  / "obszar_zagrozenia_pow_rzeki_1.shp")
oz10  = gpd.read_file(BASE / "OZP_10" / "obszar_zagrozenia_pow_rzeki_10.shp")

# wspólny CRS
gminy = gminy.to_crs(2180)
oz1   = oz1.to_crs(2180)
oz10  = oz10.to_crs(2180)

# wybór gmin (wpisz swoje)
nazwy = ["Oława", "Czernica", "Jelcz-Laskowice"]
wybrane = gminy[gminy["JPT_NAZWA_"].isin(nazwy)]

#Sprawdzenie walidacji danych w obszarach zagrożenia powodziowego 1% i 10%
print(oz1.is_valid.sum(), "z", len(oz1))
print(oz10.is_valid.sum(), "z", len(oz10))
print(gminy.is_valid.all())

# naprawa geometrii przed clip
oz1["geometry"] = oz1.make_valid()
oz10["geometry"] = oz10.make_valid()

# rozbicie Multi* i GeometryCollection na pojedyncze części
oz1 = oz1.explode(index_parts=False).reset_index(drop=True)
oz10 = oz10.explode(index_parts=False).reset_index(drop=True)

# zostają tylko poligony (odrzucamy ewentualne linie/punkty powstałe przy naprawie)
oz1 = oz1[oz1.geom_type == "Polygon"]
oz10 = oz10[oz10.geom_type == "Polygon"]

# przycięcie stref zagrożenia do gmin
przed = len(oz1)
oz1_c  = gpd.clip(oz1, wybrane)
oz10_c = gpd.clip(oz10, wybrane)
print(przed, "->", len(oz1_c))

# rysowanie i zapis
def rysuj(strefa, tytul, kolor, plik):
    fig, ax = plt.subplots(figsize=(8, 8))
    wybrane.plot(ax=ax, facecolor="none", edgecolor="black")
    strefa.plot(ax=ax, color=kolor)
    ax.set_title(tytul)
    ax.set_axis_off()
    #fig.savefig(WYNIKI / plik, dpi=200, bbox_inches="tight")

rysuj(oz10_c, "Zagrożenie powodziowe 10%", "navy", "zagrozenie_10.png")
rysuj(oz1_c,  "Zagrożenie powodziowe 1%", "steelblue", "zagrozenie_1.png")

# zapis przyciętych danych
oz10_c.to_file(WYNIKI / "wyniki.gpkg", layer="zagrozenie_10", driver="GPKG")
oz1_c.to_file(WYNIKI / "wyniki.gpkg", layer="zagrozenie_1", driver="GPKG")
# wybrane.to_file(WYNIKI / "wyniki.gpkg", layer="gminy", driver="GPKG")

#plt.show()

#ANALIZA DANYCH ZAGROŻENIA POWODZIOWEGO
print(f"---ANALIZA DANYCH ZAGROŻENIA POWODZIOWEGO--CZĘŚĆ A--PODPUNKT 2---\n")
#Print tabeli atrybutów w obszarach zagrożenia powodziowego 1% i 10%
print(f"Obszary zagrożenia powodziowego 1% (Transponowane):\n{oz1_c.head().T}")
print(f"Obszary zagrożenia powodziowego 10% (Transponowane):\n{oz10_c.head().T}")
#Sprawdzenie kompletności danych w obszarach zagrożenia powodziowego 1% i 10%
braki_1 = oz1_c.isna().sum()
print(f"Braki danych w obszarach zagrożenia 1%:\n{braki_1}")
braki_10 = oz10_c.isna().sum()
print(f"Braki danych w obszarach zagrożenia 10%:\n{braki_10}")
#Index gdzie mamy braki danych w "Opis" w obszarach zagrożenia powodziowego 1% i 10%
braki_opis_1 = oz1_c.loc[oz1_c["OPIS"].isna(), ["OPIS", "OBJECTID", "NAZWA_MPHP" ]]
braki_opis_10 = oz10_c.loc[oz10_c["OPIS"].isna(), ["OPIS", "OBJECTID", "NAZWA_MPHP"]]
print(f"Indexy z brakami danych w 'Opis' w obszarach zagrożenia 1%:\n{braki_opis_1}")
print(f"Indexy z brakami danych w 'Opis' w obszarach zagrożenia 10%:\n{braki_opis_10}")
#Sprawdzenie typów geometrii w obszarach zagrożenia powodziowego 1% i 10%
typy_geo_1 = oz1_c.geom_type
print(f"Typy geometrii w obszarach zagrożenia 1%:\n{typy_geo_1}")
typy_geo_10 = oz10_c.geom_type
print(f"Typy geometrii w obszarach zagrożenia 10%:\n{typy_geo_10}")
#Print pól atrybutowych w obszarach zagrożenia powodziowego 1% i 10%
pola_atrybutowe_1 = oz1_c.columns
print(f"Pola atrybutowe w obszarach zagrożenia 1%:\n{pola_atrybutowe_1}")
pola_atrybutowe_10 = oz10_c.columns
print(f"Pola atrybutowe w obszarach zagrożenia 10%:\n{pola_atrybutowe_10}")
#Sprawdzenie CRS w obszarach zagrożenia powodziowego 1% i 10%
crs_1 = oz1_c.crs
print(f"CRS w obszarach zagrożenia 1%:\n{crs_1}")
crs_10 = oz10_c.crs
print(f"CRS w obszarach zagrożenia 10%:\n{crs_10}")
#clip wykonany juz wyzej, crs=2180

#podpunkt B
print("\n---CZĘŚĆ B: ZASIĘG OBSZARÓW ZAGROŻONYCH---\n")

# Scenariusze w jednym słowniku: dodanie kolejnego (np. 0,2%) to jedna linia
scenariusze = {
    "10% (raz na 10 lat)": oz10_c,
    "1% (raz na 100 lat)": oz1_c,
}

pow_obszaru_km2 = wybrane.area.sum() / 1e6   # EPSG:2180 -> m², dzielimy na km²
print(f"Powierzchnia analizowanych gmin: {pow_obszaru_km2:.2f} km²")

# --- pkt 5 i 6: suma "naiwna" vs powierzchnia po usunięciu nakładania ---
wiersze = []
zasiegi = {}   # scalone geometrie (przydadzą się w mapie i części D)

for nazwa, gdf in scenariusze.items():
    suma_naiwna = gdf.area.sum() / 1e6               # pkt 5: nakładające się poligony liczone wielokrotnie
    zasieg = gdf.geometry.union_all()                # pkt 6: scalenie w obrębie scenariusza
    # (w geopandas < 1.0: gdf.geometry.unary_union)
    zasiegi[nazwa] = zasieg
    pow_unikalna = zasieg.area / 1e6

    wiersze.append({
        "scenariusz": nazwa,
        "liczba_poligonow": len(gdf),
        "suma_naiwna_km2": suma_naiwna,
        "powierzchnia_unikalna_km2": pow_unikalna,
        "nadmiar_z_nakladania_km2": suma_naiwna - pow_unikalna,
        "udzial_w_obszarze_%": pow_unikalna / pow_obszaru_km2 * 100,
    })

tab = pd.DataFrame(wiersze).set_index("scenariusz").round(3)
print(tab.T)
tab.to_csv(WYNIKI / "powierzchnie_scenariuszy.csv")

# --- pkt 7: mapa gmin + zasięg wybranego scenariusza ---
def mapa_scenariusza(nazwa, kolor, plik):
    fig, ax = plt.subplots(figsize=(9, 9))
    wybrane.plot(ax=ax, facecolor="none", edgecolor="black", linewidth=1)
    gpd.GeoSeries([zasiegi[nazwa]], crs=2180).plot(ax=ax, color=kolor, alpha=0.7)
    for _, r in wybrane.iterrows():                  # podpisy gmin
        p = r.geometry.representative_point()
        ax.annotate(r["JPT_NAZWA_"], (p.x, p.y), ha="center", fontsize=9)
    ax.set_title(f"Zasięg zagrożenia powodziowego {nazwa}")
    ax.set_axis_off()
    fig.savefig(WYNIKI / plik, dpi=200, bbox_inches="tight")
    plt.close(fig)

mapa_scenariusza("1% (raz na 100 lat)", "steelblue", "mapa_zagrozenie_1.png")

# --- pkt 8: porównanie scenariuszy ---
nazwa_max, nazwa_min = "1% (raz na 100 lat)", "10% (raz na 10 lat)"
a_max = tab.loc[nazwa_max, "powierzchnia_unikalna_km2"]
a_min = tab.loc[nazwa_min, "powierzchnia_unikalna_km2"]
print(f"\nZasięg 1% jest {a_max / a_min:.2f}x większy niż 10% (+{a_max - a_min:.2f} km²)")

# kontrola: czy 10% zawiera się w 1%? (potrzebne w części D)
poza = zasiegi[nazwa_min].difference(zasiegi[nazwa_max]).area / 1e6
print(f"Część zasięgu 10% leżąca poza zasięgiem 1%: {poza:.4f} km²")

fig, ax = plt.subplots(figsize=(7, 5))
tab["powierzchnia_unikalna_km2"].plot.bar(ax=ax, color=["navy", "steelblue"], rot=0)
for i, v in enumerate(tab["powierzchnia_unikalna_km2"]):
    ax.text(i, v, f"{v:.1f}", ha="center", va="bottom")
ax.set_ylabel("Powierzchnia zagrożona [km²]")
ax.set_xlabel("")
ax.set_title("Porównanie scenariuszy zagrożenia powodziowego")
fig.savefig(WYNIKI / "porownanie_scenariuszy.png", dpi=200, bbox_inches="tight")
plt.close(fig)



