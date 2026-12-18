# Backtest powrót do średniej (RSI(2), DAX 40 + AEX 25, EUR) 2026-12-18

Pytanie: czy kupno akcji w trendzie wzrostowym (zamknięcie nad średnią 200 dni) po krótkim spadku (RSI(2) poniżej 10) na otwarciu następnej sesji i sprzedaż po odbiciu (zamknięcie nad średnią 5 dni, najpóźniej po 5 sesjach) daje lepszy wynik niż DAX (^GDAXI)? Spółki z dzisiejszych list DAX 40 i AEX 25 (bez Francji, Włoch, Hiszpanii i Wielkiej Brytanii z powodu podatków od transakcji), dzienne notowania z Yahoo (.DE i .AS), handel w EUR. Okres danych: 2000-10-06 do 2026-12-17 (od pierwszej sesji z 200 sesjami historii). Tylko papier, bot i limity bez zmian.

## Werdykt: NO-GO

- Wynik po kosztach nie jest dodatni w: część 1, część 3.
- Sharpe w ostatnich 10 latach -0.07 jest niższy niż DAX (^GDAXI) 0.52.
- Sharpe w ostatnich 10 latach -0.07 jest niższy niż 1.00.
- Wynik roczny z ostatnich 10 lat -0.98% po odjęciu 3 pkt proc. (stres przeżywalności) to -3.98%, nie jest dodatni.

Warunki GO (ustalone przed testem): łącznie co najmniej 300 transakcji, wynik po kosztach dodatni w każdej z trzech równych części okresu, Sharpe w ostatnich 10 latach co najmniej 1,0 i co najmniej taki jak DAX kup i trzymaj (^GDAXI, indeks dochodowy: dywidendy w indeksie), wynik roczny z ostatnich 10 lat po odjęciu 3 punktów procentowych (stres przeżywalności) nadal dodatni i obrót w żadnym miesiącu nie większy niż 108,000.00 EUR.

**Uwaga: błąd przeżywalności.** Lista spółek jest dzisiejsza. Spółki, które w tym okresie zbankrutowały, zostały przejęte albo wypadły z indeksu, nie są w teście, a te, które dziś są w indeksie, w przeszłości zwykle rosły. Dla kupowania po spadkach zawyża to wynik szczególnie mocno: test kupuje spadki tylko u spółek, które potem się podniosły i przetrwały, a pomija te, których spadek był początkiem upadku albo wypadnięcia z indeksu. Wynik trzeba traktować jako górną granicę.

**Uwaga: waluta i podatki.** Wynik jest w EUR. Nie uwzględnia kursu walut (przeliczenia na PLN przy wpłacie i wypłacie, ani zmian kursu w tym czasie) ani podatku od zysków. Punkt odniesienia DAX (^GDAXI) jest także w EUR, bez przeliczania walut.

## Wyniki (po kosztach)

### cały okres (2000-10-06 do 2026-12-17)

| | transakcje | % zyskownych | średnio % | wynik EUR | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **reguła** | 4302 | 61.5% | -0.02% | -1,014.60 EUR | -0.86% | -53.83% | -0.06 |
| DAX kup i trzymaj (^GDAXI, indeks dochodowy) | | | | 13,263.00 EUR | +5.07% | -69.13% | 0.33 |

### część 1 (2000-10-06 do 2009-06-29)

| | transakcje | % zyskownych | średnio % | wynik EUR | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **reguła** | 1131 | 61.1% | -0.11% | -1,503.82 EUR | -4.01% | -41.89% | -0.28 |
| DAX kup i trzymaj (^GDAXI, indeks dochodowy) | | | | -1,456.22 EUR | -3.87% | -69.13% | -0.01 |

### część 2 (2009-06-30 do 2018-03-23)

| | transakcje | % zyskownych | średnio % | wynik EUR | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **reguła** | 1505 | 62.8% | +0.07% | 1,266.42 EUR | +2.62% | -27.00% | 0.22 |
| DAX kup i trzymaj (^GDAXI, indeks dochodowy) | | | | 7,165.91 EUR | +10.72% | -32.62% | 0.61 |

### część 3 (2018-03-26 do 2026-12-17)

| | transakcje | % zyskownych | średnio % | wynik EUR | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **reguła** | 1666 | 60.5% | -0.04% | -777.20 EUR | -1.92% | -43.20% | -0.13 |
| DAX kup i trzymaj (^GDAXI, indeks dochodowy) | | | | 5,590.13 EUR | +8.97% | -38.78% | 0.55 |

### ostatnie 10 lat (2016-12-19 do 2026-12-17)

| | transakcje | % zyskownych | średnio % | wynik EUR | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **reguła** | 1941 | 60.6% | -0.02% | -470.26 EUR | -0.98% | -42.12% | -0.07 |
| DAX kup i trzymaj (^GDAXI, indeks dochodowy) | | | | 6,038.01 EUR | +8.24% | -38.78% | 0.52 |

Wynik EUR, rocznie i obsunięcie: rachunek 5,000.00 EUR na zamknięciu każdej sesji (bez reinwestowania). Sharpe: dzienny wynik EUR / 5,000.00 EUR. Transakcja należy do okresu według dnia wejścia; kwoty według dnia, w którym powstały.

## Porównanie z DAX kup i trzymaj (^GDAXI, indeks dochodowy)

| okres | reguła: rocznie | DAX: rocznie | reguła: Sharpe | DAX: Sharpe | reguła: obsunięcie | DAX: obsunięcie |
| --- | --- | --- | --- | --- | --- | --- |
| cały okres | -0.86% | +5.07% | -0.06 | 0.33 | -53.83% | -69.13% |
| część 1 | -4.01% | -3.87% | -0.28 | -0.01 | -41.89% | -69.13% |
| część 2 | +2.62% | +10.72% | 0.22 | 0.61 | -27.00% | -32.62% |
| część 3 | -1.92% | +8.97% | -0.13 | 0.55 | -43.20% | -38.78% |
| ostatnie 10 lat | -0.98% | +8.24% | -0.07 | 0.52 | -42.12% | -38.78% |

## Obrót miesięczny (kupno + sprzedaż)

| | wartość |
| --- | --- |
| średni | 33,193.85 EUR |
| maksymalny | 62,628.40 EUR (2005-08) |
| miesiące powyżej 108,000.00 EUR | 0 z 315 |

## Sygnały

| | liczba |
| --- | --- |
| sesje nad średnią 200 dni z RSI(2) < 15 (najwyższy próg) | 27596 |
| odrzucone: cena lub obrót za niskie | 2212 |
| odrzucone: brak sesji t+1 albo ceny otwarcia | 14 |
| sygnały (RSI(2) < 10) | 16900 |
| brak miejsca | 10523 |
| spółka już w portfelu | 2027 |
| dane kończą się przed wyjściem | 0 |
| 1250 EUR nie starcza na 1 akcję | 48 |
| transakcje | 4302 |
| - wyjście: zamknięcie > średnia 5 dni | 3359 |
| - wyjście: po 5 sesjach | 943 |
| średnio sesji w pozycji | 3,31 |

## Wrażliwość (tylko informacyjnie, nie wpływa na werdykt)

Każda komórka: transakcje / wynik EUR / rocznie / Sharpe.

| okres | główny wariant | RSI(2) < 5 | RSI(2) < 15 | maks. 3 sesje | maks. 10 sesji | koszty x0 | koszty x2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cały okres | 4302 / -1,014.60 EUR / -0.86% / -0.06 | 2787 / -1,592.22 EUR / -1.45% / -0.11 | 5207 / -2,645.33 EUR / -2.83% / -0.14 | 5309 / -7,030.73 EUR / brak / -0.43 | 3750 / 1,917.62 EUR / +1.25% / 0.11 | 4302 / 9,459.24 EUR / +4.14% / 0.54 | 4302 / -11,458.06 EUR / brak / -0.67 |
| część 1 | 1131 / -1,503.82 EUR / -4.01% / -0.28 | 706 / 297.57 EUR / +0.66% / 0.07 | 1416 / -805.06 EUR / -1.99% / -0.14 | 1375 / -2,698.32 EUR / -8.50% / -0.53 | 988 / -445.50 EUR / -1.06% / -0.08 | 1131 / 1,248.47 EUR / +2.59% / 0.23 | 1131 / -4,272.52 EUR / -19.81% / -0.79 |
| część 2 | 1505 / 1,266.42 EUR / +2.62% / 0.22 | 1011 / 1,314.65 EUR / +2.71% / 0.27 | 1788 / -293.22 EUR / -0.69% / -0.05 | 1860 / -982.01 EUR / -2.47% / -0.18 | 1306 / 2,871.60 EUR / +5.34% / 0.50 | 1505 / 4,957.70 EUR / +8.21% / 0.86 | 1505 / -2,422.10 EUR / -7.31% / -0.43 |
| część 3 | 1666 / -777.20 EUR / -1.92% / -0.13 | 1070 / -3,204.44 EUR / -11.06% / -0.60 | 2003 / -1,547.04 EUR / -4.15% / -0.23 | 2074 / -3,350.39 EUR / -11.92% / -0.60 | 1456 / -508.48 EUR / -1.22% / -0.08 | 1666 / 3,253.07 EUR / +5.90% / 0.52 | 1666 / -4,763.44 EUR / -29.48% / -0.78 |
| ostatnie 10 lat | 1941 / -470.26 EUR / -0.98% / -0.07 | 1266 / -3,231.05 EUR / -9.87% / -0.54 | 2324 / -1,633.34 EUR / -3.88% / -0.21 | 2419 / -3,830.06 EUR / -13.52% / -0.61 | 1690 / 184.51 EUR / +0.36% / 0.03 | 1941 / 4,230.41 EUR / +6.32% / 0.60 | 1941 / -5,129.65 EUR / brak / -0.75 |

## Dane

| | liczba |
| --- | --- |
| na listach DAX 40 i AEX 25 | 65 |
| - DAX 40 | 40 |
| - AEX 25 | 25 |
| użyte | 65 |
| za mało notowań (do 200 sesji) | 0 |
| brakuje (nie ma w pamięci podręcznej / nie pobrano) | 0 |

Za mało notowań: brak.

Brakujące spółki: brak.

- DAX 40: 40 symboli (Wikipedia, lista z dnia pobrania, https://en.wikipedia.org/wiki/DAX); zmienione na .DE: AIR.PA -> AIR.DE.
- AEX 25: 25 symboli (Wikipedia, lista z dnia pobrania, https://en.wikipedia.org/wiki/AEX_index).
- Dane: Yahoo (dzienne notowania i splity, ^GDAXI jako punkt odniesienia); Stooq tylko jako zapas, użyty dla: żadnej spółki.
- Pamięć podręczna osobna dla wariantu EU (repo/cache/eu-<dzień>).

## Założenia i ograniczenia

- RSI(2) Wildera z cen zamknięcia (pierwsze średnie zysków i strat to zwykła średnia 2 pierwszych zmian, potem średnia wygładzana: (poprzednia x 1 + dzisiejsza) / 2). Bez strat RSI = 100. Średnie 200 i 5 dni to zwykłe średnie z zamknięć, z dniem bieżącym.
- Sygnał na zamknięciu sesji t: zamknięcie > średnia 200 dni i RSI(2) < 10. Filtr ceny (> 5 EUR) na zamknięciu t (Yahoo podaje ceny po splitach; cofnięto je o splity), średni obrót (cena x wolumen) z 50 sesji do t włącznie > 5 mln EUR.
- Wejście po cenie otwarcia t+1 (założenie: zlecenie trafia na aukcję otwarcia), wielkość pozycji na tej cenie. Wyjście na zamknięciu pierwszej sesji, w której zamknięcie jest powyżej średniej 5 dni (dzień wejścia liczy się jako pierwsza sesja), najpóźniej na zamknięciu 5. sesji. Bez stopu.
- Koszt 0,10% na stronę (spread i poślizg), bez prowizji i podatków, gotówka bez odsetek. Całe akcje, najwyżej 1,250.00 EUR na pozycję, najwyżej 4 naraz, jedna pozycja na spółkę; przy nadmiarze sygnałów najniższe RSI(2). Pozycja sprzedana na zamknięciu zwalnia miejsce dopiero od następnej sesji.
- Ceny Yahoo bez korekty o dywidendy; dywidendy w trakcie transakcji nie są doliczane. DAX kup i trzymaj z indeksu dochodowego ^GDAXI (dywidendy są w indeksie), w EUR, bez przeliczania walut.
- Sharpe: dzienne zwroty, razy pierwiastek z 252, stopa wolna od ryzyka 0. Trzy części okresu mają tyle samo sesji. Warunek Sharpe porównuje wartości bez zaokrąglenia.
- Kalendarz sesji z ^GDAXI (Xetra). Wynik z dnia, w którym Xetra nie handluje, a Amsterdam tak (np. 24 i 31 grudnia), liczy się do następnej sesji Xetry.
- Stres przeżywalności: od wyniku rocznego z ostatnich 10 lat odjęto 3 punkty procentowe; to prosta poprawka na błąd przeżywalności, nie jego pomiar.

Gotowe dla koordynatora
