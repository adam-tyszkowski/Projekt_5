# Projekt 5 – Raport z wykonania Części C i D

**Temat:** Ocena przestrzennego zagrożenia powodziowego w wybranych gminach Dolnego Śląska  
**Obszar badań (z części A i B):** 4 gminy w dolinie Odry w układzie `EPSG:2180`:
- `0215042` – **Oława (gm. wiejska)**: `234,35 km²`
- `0215033` – **Jelcz-Laskowice (gm. miejsko-wiejska)**: `167,45 km²`
- `0223012` – **Czernica (gm. wiejska)**: `83,56 km²`
- `0215011` – **Oława (gm. miejska)**: `27,33 km²`  
*(Łączna powierzchnia badanego obszaru: `512,70 km²`)*

> **Uwaga metodyczna (dane PRG):** W Państwowym Rejestrze Granic (`A03_Granice_gmin.shp`) gmina miejska Oława (`0215011`) oraz gmina wiejska Oława (`0215042`) posiadają identyczną wartość atrybutu `JPT_NAZWA_` równą `"Oława"`. W obliczeniach części C i D agregacja i złączenia prowadzone są po unikalnym kodzie TERYT (`JPT_KOD_JE`), z jawnym rozróżnieniem typu gminy.

---

## Część C. Zagrożenie powodziowe w gminach (punkty 9–12)

### 9–10. Przecięcie warstw (`overlay()`) oraz powierzchnia i udział procentowy w gminach

Warstwy stref zagrożenia powodziowego (`10%` – raz na 10 lat oraz `1%` – raz na 100 lat) przecięto z granicami gmin za pomocą `gpd.overlay(..., how="intersection")` (warstwy zapisane jako `c_overlay_10` i `c_overlay_1` w `wyniki/wyniki_c_d.gpkg`), a następnie zagregowano po `JPT_KOD_JE` w celu wyeliminowania ewentualnego podwójnego zliczania nakładających się poligonów.

#### Scenariusz 10% (raz na 10 lat) – łączny zasięg: `34,5092 km²`

| Gmina | TERYT | Pow. gminy [km²] | Pow. zagrożona [km²] | Pow. zagrożona [ha] | Udział w gminie [%] |
|---|---:|---:|---:|---:|---:|
| Oława (gm. wiejska) | `0215042` | 234,3509 | 15,4992 | 1549,92 | 6,61% |
| Czernica (gm. wiejska) | `0223012` | 83,5638 | 8,5964 | 859,64 | 10,29% |
| Jelcz-Laskowice (gm. miejsko-wiejska) | `0215033` | 167,4531 | 8,0012 | 800,12 | 4,78% |
| Oława (gm. miejska) | `0215011` | 27,3347 | 2,4123 | 241,23 | 8,83% |

#### Scenariusz 1% (raz na 100 lat) – łączny zasięg: `73,2882 km²`

| Gmina | TERYT | Pow. gminy [km²] | Pow. zagrożona [km²] | Pow. zagrożona [ha] | Udział w gminie [%] |
|---|---:|---:|---:|---:|---:|
| Oława (gm. wiejska) | `0215042` | 234,3509 | 47,6782 | 4767,82 | 20,34% |
| Jelcz-Laskowice (gm. miejsko-wiejska) | `0215033` | 167,4531 | 13,2136 | 1321,36 | 7,89% |
| Czernica (gm. wiejska) | `0223012` | 83,5638 | 9,6880 | 968,80 | 11,59% |
| Oława (gm. miejska) | `0215011` | 27,3347 | 2,7084 | 270,84 | 9,91% |

---

### 11–12. Ranking gmin i porównanie zmian pozycji

Pełne zestawienie zapisano w pliku [c_ranking_porownanie.csv](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/wyniki/c_ranking_porownanie.csv) oraz zwizualizowano na wykresie [c_ranking_gmin.png](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/wyniki/c_ranking_gmin.png).

| Scenariusz | Gmina | Ranga wg pow. [km²] | Ranga wg udziału [%] | Zmiana pozycji (`pow − udział`) |
|---|---|---:|---:|---:|
| 10% (raz na 10 lat) | Oława (gm. wiejska) | 1 | 3 | **−2** |
| 10% (raz na 10 lat) | Czernica (gm. wiejska) | 2 | 1 | +1 |
| 10% (raz na 10 lat) | Jelcz-Laskowice (gm. miejsko-wiejska) | 3 | 4 | −1 |
| 10% (raz na 10 lat) | Oława (gm. miejska) | 4 | 2 | **+2** |
| 1% (raz na 100 lat) | Oława (gm. wiejska) | 1 | 1 | 0 |
| 1% (raz na 100 lat) | Jelcz-Laskowice (gm. miejsko-wiejska) | 2 | 4 | **−2** |
| 1% (raz na 100 lat) | Czernica (gm. wiejska) | 3 | 2 | +1 |
| 1% (raz na 100 lat) | Oława (gm. miejska) | 4 | 3 | +1 |

**Wnioski z porównania rankingów:**
- **W scenariuszu 10% (największa zmiana o 2 pozycje):**
  - **Oława (gm. miejska)** awansuje z **4. miejsca** pod względem powierzchni bezwzględnej (`2,41 km²`) na **2. miejsce** pod względem udziału procentowego (**8,83%**), ponieważ jest najmniejszą powierzchniowo gminą w zestawieniu (`27,33 km²`).
  - **Oława (gm. wiejska)** spada odwrotnie – z **1. miejsca** wg powierzchni (`15,50 km²`) na **3. miejsce** wg udziału procentowego (**6,61%**), ze względu na bardzo dużą powierzchnię całkowitą gminy (`234,35 km²`).
- **W scenariuszu 1% (największa zmiana o 2 pozycje):**
  - **Jelcz-Laskowice (gm. miejsko-wiejska)** spada z **2. miejsca** pod względem bezwzględnej powierzchni zagrożonej (`13,21 km²`) na **4. (ostatnie) miejsce** w rankingu procentowym (**7,89%**), gdyż przeważająca część tej rozległej gminy (`167,45 km²`) leży poza doliną Odry.
  - **Oława (gm. wiejska)** zajmuje w scenariuszu 1% **1. miejsce w obu rankingach** (`47,68 km²` oraz `20,34%`).

---

## Część D. Rozszerzona analiza przestrzenna (punkty 13–16)

### 13. Obszary występujące wyłącznie w scenariuszu o większym zasięgu (`difference()`)

Dla dwóch dostępnych scenariuszy (`1%` oraz `10%`) wyznaczono różnicę geometryczną `1% \ 10%` za pomocą metody `.difference()` (warstwa `d_tylko_1_bez_10` w `wyniki/wyniki_c_d.gpkg`, mapa [d_roznica_scenariuszy.png](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/wyniki/d_roznica_scenariuszy.png)):
- Łączna powierzchnia obszarów zagrożonych wyłącznie w scenariuszu **1%** (niezalanych w scenariuszu 10%): **`38,7790 km²`** (co dokładnie odpowiada różnicy `73,2882 − 34,5092 = 38,7790 km²`).
- Po rozbiciu na pojedyncze poligony różnica składa się z **649** poligonów (głównie rozległe terasy zalewowe wzdłuż Odry i Oławy oraz drobne obniżenia przygraniczne).
- Kontrola zawierania: część strefy 10% wykraczająca poza 1% wynosi praktycznie `0,0000 km²` (`2,92 × 10⁻⁷ km²`, czyli śladowy błąd numeryczny rzędu `0,29 m²`).

---

### 14. Gminy o największym przyroście powierzchni zagrożonej między scenariuszami

Wyniki zestawiono w pliku [d_przyrost_w_gminach.csv](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/wyniki/d_przyrost_w_gminach.csv):

| Gmina | Pow. 10% [km²] | Pow. 1% [km²] | Przyrost netto [km²] | Przyrost względny [%] | Wzrost udziału [p.p.] | Udział w całym przyroście [%] |
|---|---:|---:|---:|---:|---:|---:|
| **Oława (gm. wiejska)** | 15,4992 | 47,6782 | **+32,1790** | **+207,62%** | **+13,73 p.p.** | **82,98%** |
| Jelcz-Laskowice (gm. miejsko-wiejska) | 8,0012 | 13,2136 | +5,2124 | +65,15% | +3,11 p.p. | 13,44% |
| Czernica (gm. wiejska) | 8,5964 | 9,6880 | +1,0915 | +12,70% | +1,31 p.p. | 2,81% |
| Oława (gm. miejska) | 2,4123 | 2,7084 | +0,2961 | +12,27% | +1,08 p.p. | 0,76% |

**Interpretacja:** Zdecydowanie największy przyrost wykazuje **Oława (gm. wiejska)** – zarówno bezwzględny (`+32,18 km²`, co stanowi aż **82,98%** całego przyrostu w badanym obszarze), jak i względny (**+207,6%** – ponad trzykrotne zwiększenie strefy zalewu) oraz udziałowy (`+13,73 p.p.`). Z kolei w **Oławie (gm. miejskiej)** i **Czernicy** przyrost między Q10% a Q1% jest stosunkowo niewielki (`~12–13%`), ponieważ większa część terenów zalewowych ulega zalaniu już przy wodzie dziesięcioletniej lub jest ograniczona ukształtowaniem doliny i obwałowaniami.

---

### 15. Łączenie fragmentów za pomocą `dissolve()` i porównanie geometrii

Zestawienie zapisano w pliku [d_dissolve_porownanie.csv](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/wyniki/d_dissolve_porownanie.csv) i na wykresie [d_dissolve_porownanie.png](file:///c:/Users/augus/OneDrive/Desktop/projekt_python_moj/wyniki/d_dissolve_porownanie.png):

| Scenariusz | Etap przetwarzania | Liczba geometrii | Typy geometrii | Łączna pow. [km²] | Średnia pow. obiektu [km²] |
|---|---|---:|---|---:|---:|
| **10%** | Przed `dissolve()` (rekordy przycięte) | 4 | MultiPolygon | 34,5092 | 8,6273 |
| **10%** | Przed `dissolve()` (po `explode()`) | 33 | Polygon | 34,5092 | 1,0457 |
| **10%** | Po `dissolve()` (całość, `by=None`) | **1** | MultiPolygon | 34,5092 | 34,5092 |
| **10%** | Po `dissolve().explode()` (spójne komponenty) | 32 | Polygon | 34,5092 | 1,0784 |
| **10%** | Po `dissolve(by="NAZWA_MPHP")` (wg rzeki) | **3** | MultiPolygon | 34,5092 | 11,5031 |
| **10%** | Po `overlay()` z gminami → `dissolve(by="JPT_KOD_JE")` | 9 → **4** | MultiPolygon | 34,5092 | 3,8344 → 8,6273 |
| **1%** | Przed `dissolve()` (rekordy przycięte) | 4 | MultiPolygon | 73,2882 | 18,3220 |
| **1%** | Przed `dissolve()` (po `explode()`) | 13 | Polygon | 73,2882 | 5,6376 |
| **1%** | Po `dissolve()` (całość, `by=None`) | **1** | MultiPolygon | 73,2882 | 73,2882 |
| **1%** | Po `dissolve().explode()` (spójne komponenty) | 12 | Polygon | 73,2882 | 6,1073 |
| **1%** | Po `dissolve(by="NAZWA_MPHP")` (wg rzeki) | **3** | MultiPolygon | 73,2882 | 24,4294 |
| **1%** | Po `overlay()` z gminami → `dissolve(by="JPT_KOD_JE")` | 9 → **4** | MultiPolygon | 73,2882 | 8,1431 → 18,3220 |

**Wnioski:**
- `dissolve()` bez grupowania scala wszystkie obiekty w jedną geometrię (`1 MultiPolygon`), a po ponownym `explode()` redukuje liczbę rozłącznych poligonów (`33 → 32` dla 10% oraz `13 → 12` dla 1%), łącząc stykające się strefy na ujściach rzek.
- `dissolve(by="NAZWA_MPHP")` redukuje 4 rekordy do **3** rzek (`Odra`, `Oława`, `Widawa`), scalając dwa rozdzielone odcinki/obiekty rzeki Oławy.
- `dissolve(by="JPT_KOD_JE")` na warstwie po `overlay()` redukuje `9` fragmentów (gmina × rzeka) do dokładnie `4` obiektów gminnych, przy zachowaniu identycznej łącznej powierzchni (`34,5092 km²` i `73,2882 km²`), ponieważ w badanym wycinku strefy poszczególnych rzek praktycznie nie nakładają się na siebie.

---

### 16. Dlaczego mapa zagrożenia powodziowego nie przedstawia rzeczywistego przebiegu konkretnej powodzi i nie powinna być traktowana jako prognoza bieżąca?

1. **Charakter probabilistyczno-statystyczny, a nie zdarzeniowy:** Mapy zagrożenia powodziowego (MZP), opracowywane przez PGW Wody Polskie w ramach projektu ISOK (wdrożenie unijnej Dyrektywy Powodziowej 2007/60/WE oraz przepisów ustawy *Prawo wodne*), ilustrują teoretyczne zasięgi zalewu dla statystycznych prawdopodobieństw przewyższenia przepływów maksymalnych (np. $Q_{10\%}$ – raz na 10 lat, $Q_{1\%}$ – raz na 100 lat). Nie jest to rekonstrukcja konkretnego historycznego wezbrania ani symulacja realnie nadchodzącej fali powodziowej.
2. **Idealizacja założeń modeli hydraulicznych (1D/2D):** Modelowanie zakłada przyjęte kształty fali wezbraniowej, uśrednione współczynniki szorstkości koryta i terenów zalewowych oraz w standardowych wariantach (`Q10%`, `Q1%`) zakłada pełną drożność mostów/przepustów i brak przerwania obwałowań. W rzeczywistej powodzi ogromną rolę odgrywają zjawiska nieprzewidywalne: zatory lodowe lub rumoszowe, podmycia skarp, lokalne przelania czy przerwania wałów (dla których istnieje odrębny scenariusz `WZ`).
3. **Brak odniesienia do bieżącej sytuacji hydrometeorologicznej:** MZP są opracowaniem statycznym (aktualizowanym w cyklach 6-letnich). Nie uwzględniają aktualnego stanu wody w rzekach, stopnia nasycenia gruntu wilgocią, aktualnego przestrzennego rozkładu opadów, tempa topnienia pokrywy śnieżnej ani operacyjnej pracy zbiorników retencyjnych, polderów i jazów podczas konkretnej akcji powodziowej.
4. **Ograniczony zakres źródeł powodzi:** Analizowane warstwy (`obszar_zagrozenia_pow_rzeki_*`) dotyczą wyłącznie wód płynących objętych modelowaniem hydraulicznym (tu: Odry, Oławy i Widawy). Mapa nie obrazuje lokalnych podtopień wywołanych deszczami nawalnymi (*flash floods*), spływu powierzchniowego poza dolinami rzecznymi, niewydolności kanalizacji deszczowej ani podnoszenia się zwierciadła wód gruntowych.
5. **Aktualność danych wysokościowych (NMT) i zmian terenowych:** Zasięgi wyznaczono na podstawie Numerycznego Modelu Terenu z momentu opracowania mapy (wersja z 2022 r.), dlatego mogą nie odzwierciedlać późniejszych robót hydrotechnicznych, modernizacji wałów, nowych nasypów drogowych czy przekształceń zabudowy.
6. **Przeznaczenie planistyczne, a nie operacyjne:** MZP służą do długofalowego planowania przestrzennego (miejscowe plany zagospodarowania przestrzennego, decyzje o warunkach zabudowy, wyznaczanie obszarów szczególnego zagrożenia powodzią) oraz zarządzania ryzykiem. Do oceny bieżącego zagrożenia i prowadzenia akcji ratowniczych służą operacyjne prognozy oraz ostrzeżenia hydrologiczno-meteorologiczne IMGW-PIB i komunikaty Centrów Zarządzania Kryzysowego.
