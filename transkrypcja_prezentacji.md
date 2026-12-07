# Projekt 5. Ocena przestrzennego zagrożenia powodziowego w wybranych gminach Dolnego Śląska

Transkrypcja prezentacji dla czterech osób. Łączny czas: około 15 minut (ok. 3–4 minuty na osobę).

---

## Osoba 1 – Wprowadzenie, obszar badań i przygotowanie danych (Część A)

**[Slajd 1 – tytuł]**

Dzień dobry. Przedstawimy projekt numer pięć: ocenę przestrzennego zagrożenia powodziowego w wybranych gminach Dolnego Śląska. Naszym celem było określenie, jaka powierzchnia terenów jest zagrożona powodzią w dolinie Odry, oraz porównanie, jak bardzo narażone są poszczególne gminy w różnych scenariuszach.

**[Slajd 2 – obszar badań]**

Wybraliśmy cztery sąsiadujące gminy położone nad Odrą, na południowy wschód od Wrocławia: gminę miejską Oława, gminę wiejską Oława, gminę miejsko-wiejską Jelcz-Laskowice oraz gminę wiejską Czernica. Razem zajmują one około 512,7 km². Ważna uwaga już na starcie: w Państwowym Rejestrze Granic gmina miejska i gmina wiejska Oława mają dokładnie tę samą nazwę. Dlatego gminy wybieramy po siedmiocyfrowym kodzie TERYT, a nie po nazwie – inaczej obie Oławy zlałyby się w jedną jednostkę.

**[Slajd 3 – dane źródłowe]**

Korzystamy z dwóch źródeł. Granice gmin pochodzą z Państwowego Rejestru Granic udostępnianego przez GUGiK. Strefy zagrożenia to mapy zagrożenia powodziowego Wód Polskich – używamy dwóch scenariuszy: dziesięcioprocentowego, czyli wody, która statystycznie pojawia się raz na 10 lat, oraz jednoprocentowego, czyli wody stuletniej. Warstwy obejmują całą Polskę i zajmują po około 300 MB w archiwach ZIP, więc wczytujemy je bezpośrednio z archiwów z filtrem przestrzennym – do pamięci trafia tylko fragment przecinający nasze gminy.

**[Slajd 4 – eksploracja i naprawa danych]**

W ramach eksploracji sprawdziliśmy typy geometrii, pola atrybutowe, układ współrzędnych i kompletność danych. W warstwach zagrożenia jedyne braki dotyczą pola opisowego OPIS, a w warstwie gmin – pól pomocniczych, których nie używamy. Wszystkie warstwy przeliczamy do układu PUWG 1992, czyli EPSG:2180, w którym powierzchnie liczymy w metrach kwadratowych. Geometrie naprawiamy funkcją `make_valid()`, rozbijamy na pojedyncze poligony i odrzucamy artefakty bez powierzchni, takie jak linie czy punkty. Dopiero tak przygotowane strefy przycinamy funkcją `clip()` do granic gmin. Wynik zapisujemy w małym pliku GeoPackage, dzięki czemu dalsza analiza nie wymaga ponownego wczytywania danych krajowych.

Teraz oddaję głos – części B i C.

---

## Osoba 2 – Zasięg zagrożenia i zagrożenie w gminach (Części B i C)

**[Slajd 5 – zasięg scenariuszy]**

Najpierw policzyliśmy łączną powierzchnię zagrożoną w całym obszarze. Scenariusz dziesięcioprocentowy obejmuje 34,51 km², czyli 6,7% powierzchni badanych gmin. Scenariusz jednoprocentowy obejmuje 73,29 km², czyli 14,3%. Woda stuletnia zajmuje więc obszar 2,12 razy większy niż woda dziesięcioletnia.

**[Slajd 6 – nakładanie się poligonów]**

Polecenie wymagało policzenia powierzchni po wyeliminowaniu nakładających się fragmentów w obrębie scenariusza. Porównujemy więc zwykłą sumę powierzchni poligonów z powierzchnią ich sumy geometrycznej, czyli `union_all()`. W naszych danych obie wartości są równe – strefy nie nakładają się na siebie. Sprawdziliśmy też, czy zasięg dziesięcioprocentowy mieści się w jednoprocentowym: poza nim leży praktycznie zero km², co potwierdza, że scenariusze są zagnieżdżone.

**[Slajd 7 – overlay z gminami]**

W części C przecięliśmy strefy zagrożenia z poligonami gmin funkcją `overlay()`. Przed policzeniem powierzchni fragmenty w każdej gminie łączymy, żeby nic nie zostało policzone dwukrotnie. Kontrola: suma powierzchni zagrożonych we wszystkich gminach jest równa całkowitemu zasięgowi scenariusza.

**[Slajd 8 – wyniki dla gmin]**

W scenariuszu jednoprocentowym zdecydowanie najwięcej terenów zagrożonych ma gmina wiejska Oława – 47,68 km², czyli 20,3% jej powierzchni. Dalej są Jelcz-Laskowice z 13,21 km², Czernica z 9,69 km² i gmina miejska Oława z 2,71 km².

**[Slajd 9 – rankingi]**

Najciekawsze jest porównanie dwóch rankingów: według powierzchni bezwzględnej i według udziału procentowego. W scenariuszu dziesięcioprocentowym gmina miejska Oława jest ostatnia pod względem powierzchni, ale druga pod względem udziału – awansuje o dwie pozycje. Gmina wiejska Oława spada z pierwszego na trzecie miejsce, a najwyższy udział, ponad 10%, ma Czernica. W scenariuszu jednoprocentowym największą zmianę ma Jelcz-Laskowice: drugie miejsce według powierzchni, ale ostatnie według udziału. Wniosek: duża gmina może mieć dużo zagrożonych hektarów, a mimo to relatywnie niską ekspozycję – i odwrotnie.

Przekazuję głos – część D.

---

## Osoba 3 – Rozszerzona analiza przestrzenna (Część D)

**[Slajd 10 – różnica scenariuszy]**

W części D wyznaczyliśmy funkcją `difference()` obszary, które występują wyłącznie w scenariuszu jednoprocentowym, czyli tereny zalewane dopiero przez wodę stuletnią. To 38,78 km², rozbite na 649 poligonów. Na mapie zaznaczamy je na pomarańczowo, na tle granatowego zasięgu wody dziesięcioletniej.

**[Slajd 11 – przyrost w gminach]**

Następnie sprawdziliśmy, gdzie ten przyrost się koncentruje. Prawie 83% całego przyrostu przypada na gminę wiejską Oława – to 32,18 km², a zasięg w tej gminie rośnie ponad trzykrotnie. Jelcz-Laskowice zyskują 5,21 km², Czernica 1,09 km², a gmina miejska Oława zaledwie 0,3 km². Kontrolnie porównaliśmy przyrost policzony z tabel z powierzchnią warstwy różnicy w każdej gminie – wartości się zgadzają.

**[Slajd 12 – dissolve]**

Funkcją `dissolve()` połączyliśmy fragmenty stref w większe obiekty i porównaliśmy liczbę oraz powierzchnię geometrii. Dla scenariusza dziesięcioprocentowego mamy 4 rekordy, które po rozbiciu dają 33 poligony. Po scaleniu powstaje jedna geometria wieloczęściowa złożona z 32 spójnych części, a po scaleniu według rzek – trzy obiekty: Odra, Oława i Widawa. Dla scenariusza jednoprocentowego liczba poligonów spada z 13 do 12. Liczba geometrii się zmienia, a łączna powierzchnia pozostaje dokładnie taka sama.

**[Slajd 13 – dlaczego mapa zagrożenia to nie prognoza]**

Ważne zastrzeżenie: mapa zagrożenia powodziowego nie przedstawia przebiegu konkretnej powodzi i nie jest prognozą bieżącą. Po pierwsze, to scenariusz statystyczny – prawdopodobieństwo przekroczenia przepływu, a nie symulacja konkretnej fali. Po drugie, model hydrauliczny zakłada wyidealizowane warunki: szczelne wały, drożne mosty, przyjętą szorstkość doliny. Po trzecie, mapa nie uwzględnia bieżącego stanu wód, opadów ani pracy zbiorników. Po czwarte, obejmuje tylko modelowane rzeki – bez podtopień opadowych i wód gruntowych. Wreszcie mapy aktualizuje się co sześć lat, więc nie odzwierciedlają nowych nasypów czy zabudowy. To narzędzie planistyczne; do ostrzegania służą prognozy IMGW-PIB.

Teraz ostatnia część – wizualizacje i aplikacja.

---

## Osoba 4 – Wizualizacja, wnioski, Folium i Streamlit (Części E, F i G)

**[Slajd 14 – wizualizacje statyczne]**

W części E przygotowaliśmy trzy kluczowe wizualizacje: mapę porównawczą obu scenariuszy z zaznaczoną różnicą, kartogram udziału powierzchni zagrożonej w gminach oraz wykres rankingu gmin. Na kartogramie od razu widać, że w scenariuszu stuletnim najciemniejsza jest gmina wiejska Oława, a w dziesięcioletnim – Czernica.

**[Slajd 15 – wnioski]**

Nasze trzy główne wnioski. Pierwszy: powierzchnia bezwzględna i udział procentowy dają różne obrazy zagrożenia, dlatego rankingi gmin trzeba czytać razem. Drugi: przejście z wody dziesięcioletniej do stuletniej ponad dwukrotnie zwiększa zasięg, a przyrost jest silnie skoncentrowany – ponad 80% przypada na jedną gminę. Trzeci: sama powierzchnia zalewu nie mówi wszystkiego o ryzyku, bo tak samo traktuje pola, lasy i zabudowę – pełna ocena wymagałaby danych o ludności i infrastrukturze krytycznej.

**[Slajd 16 – mapa Folium]**

W części F przygotowaliśmy interaktywną mapę Folium. Można na niej przełączać podkłady Esri – topograficzny, jasny i satelitarny – oraz włączać warstwy obu scenariuszy i warstwę różnicy. Po najechaniu na gminę pojawia się dymek z jej powierzchnią i zagrożeniem w obu scenariuszach, a po kliknięciu – wykres słupkowy porównujący scenariusze.

**[Slajd 17 – demonstracja aplikacji Streamlit]**

W części G zbudowaliśmy aplikację Streamlit. W panelu bocznym wybieramy gminę i scenariusz powodziowy. Aplikacja ma cztery zakładki: eksplorator gminy z mapą przybliżoną do wybranej jednostki i wskaźnikami; kartogram i ranking, w których wybrana gmina jest wyróżniona; mapę porównawczą z animacją narastania zalewu od wody dziesięcioletniej do stuletniej; oraz zakładkę z interpretacją i wnioskami. *(Krótka demonstracja: wybór gminy wiejskiej Oława, przełączenie scenariusza, włączenie animacji.)*

**[Slajd 18 – jakość kodu]**

Na koniec kilka słów o kodzie. Cała analiza jest jednym pakietem Pythona, w którym każdy moduł odpowiada części polecenia, a pełne obliczenia wraz z zapisem tabel, wykresów i mapy trwają około pięciu sekund. Wyniki są sprawdzane przez 27 testów automatycznych – na danych syntetycznych o znanych powierzchniach oraz na danych rzeczywistych. Podczas porządkowania kodu znaleźliśmy i naprawiliśmy błąd, przez który kody TERYT traciły wiodące zero przy odczycie z pliku CSV, przez co kartogram nie łączył się z danymi.

Dziękujemy za uwagę. Chętnie odpowiemy na pytania.
