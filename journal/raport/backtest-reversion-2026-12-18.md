# Backtest powrót do średniej (RSI(2), S&P 500) 2026-12-18

Pytanie: czy kupno akcji w trendzie wzrostowym (zamknięcie nad średnią 200 dni) po krótkim spadku (RSI(2) poniżej 10) na otwarciu następnej sesji i sprzedaż po odbiciu (zamknięcie nad średnią 5 dni, najpóźniej po 5 sesjach) daje lepszy wynik niż SPY? Spółki z dzisiejszej listy S&P 500, dzienne notowania z Yahoo. Okres danych: 2000-10-16 do 2026-12-11 (od pierwszej sesji z 200 sesjami historii). Tylko papier, bot i limity bez zmian.

## Werdykt: NO-GO

- Sharpe w ostatnich 10 latach 0.54 jest niższy niż SPY 0.80.

Warunki GO (ustalone przed testem): łącznie co najmniej 300 transakcji, wynik po kosztach dodatni w każdej z trzech równych części okresu, Sharpe w ostatnich 10 latach co najmniej taki jak SPY kup i trzymaj z dywidendami i obrót w żadnym miesiącu nie większy niż $108,000.00.

**Uwaga: błąd przeżywalności.** Lista spółek jest dzisiejsza. Spółki, które w tym okresie zbankrutowały, zostały przejęte albo wypadły z indeksu, nie są w teście, a te, które dziś są w indeksie, w przeszłości zwykle rosły. Dla kupowania po spadkach zawyża to wynik szczególnie mocno: test kupuje spadki tylko u spółek, które potem się podniosły i przetrwały, a pomija te, których spadek był początkiem upadku albo wypadnięcia z indeksu. Wynik trzeba traktować jako górną granicę.

## Wyniki (po kosztach)

### cały okres (2000-10-16 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **reguła** | 7318 | 63.7% | +0.18% | $15,810.25 | +5.60% | -23.31% | 0.63 |
| SPY kup i trzymaj (dywidendy) | | | | $35,739.08 | +8.35% | -55.20% | 0.52 |

### część 1 (2000-10-16 do 2009-07-07)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **reguła** | 2405 | 64.2% | +0.21% | $6,451.50 | +9.96% | -23.31% | 0.72 |
| SPY kup i trzymaj (dywidendy) | | | | -$1,254.29 | -3.25% | -55.20% | -0.03 |

### część 2 (2009-07-08 do 2018-03-22)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **reguła** | 2458 | 63.4% | +0.17% | $4,679.88 | +7.88% | -19.42% | 0.66 |
| SPY kup i trzymaj (dywidendy) | | | | $12,862.36 | +15.75% | -18.61% | 1.06 |

### część 3 (2018-03-23 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **reguła** | 2455 | 63.5% | +0.16% | $4,678.88 | +7.87% | -31.54% | 0.53 |
| SPY kup i trzymaj (dywidendy) | | | | $10,222.21 | +13.61% | -33.70% | 0.77 |

### ostatnie 10 lat (2016-12-12 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **reguła** | 2842 | 63.2% | +0.16% | $5,262.75 | +7.45% | -28.41% | 0.54 |
| SPY kup i trzymaj (dywidendy) | | | | $13,242.58 | +13.81% | -33.70% | 0.80 |

Wynik $, rocznie i obsunięcie: rachunek $5,000.00 na zamknięciu każdej sesji (bez reinwestowania). Sharpe: dzienny wynik $ / $5,000.00. Transakcja należy do okresu według dnia wejścia; dolary według dnia, w którym powstały.

## Porównanie z SPY kup i trzymaj (z dywidendami)

| okres | reguła: rocznie | SPY: rocznie | reguła: Sharpe | SPY: Sharpe | reguła: obsunięcie | SPY: obsunięcie |
| --- | --- | --- | --- | --- | --- | --- |
| cały okres | +5.60% | +8.35% | 0.63 | 0.52 | -23.31% | -55.20% |
| część 1 | +9.96% | -3.25% | 0.72 | -0.03 | -23.31% | -55.20% |
| część 2 | +7.88% | +15.75% | 0.66 | 1.06 | -19.42% | -18.61% |
| część 3 | +7.87% | +13.61% | 0.53 | 0.77 | -31.54% | -33.70% |
| ostatnie 10 lat | +7.45% | +13.81% | 0.54 | 0.80 | -28.41% | -33.70% |

## Obrót miesięczny (kupno + sprzedaż)

| | wartość |
| --- | --- |
| średni | $55,852.96 |
| maksymalny | $78,205.67 (2010-03) |
| miesiące powyżej $108,000.00 | 0 z 315 |

## Sygnały

| | liczba |
| --- | --- |
| sesje nad średnią 200 dni z RSI(2) < 15 (najwyższy próg) | 241015 |
| odrzucone: cena lub obrót za niskie | 7993 |
| odrzucone: brak sesji t+1 albo ceny otwarcia | 98 |
| sygnały (RSI(2) < 10) | 153255 |
| brak miejsca | 143493 |
| spółka już w portfelu | 2215 |
| dane kończą się przed wyjściem | 141 |
| 1250 $ nie starcza na 1 akcję | 88 |
| transakcje | 7318 |
| - wyjście: zamknięcie > średnia 5 dni | 5745 |
| - wyjście: po 5 sesjach | 1573 |
| średnio sesji w pozycji | 3,28 |

## Wrażliwość (tylko informacyjnie, nie wpływa na werdykt)

Każda komórka: transakcje / wynik $ / rocznie / Sharpe.

| okres | główny wariant | RSI(2) < 5 | RSI(2) < 15 | maks. 3 sesje | maks. 10 sesji | koszty x0 | koszty x2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cały okres | 7318 / $15,810.25 / +5.60% / 0.63 | 6386 / $14,085.82 / +5.25% / 0.62 | 7645 / $16,852.23 / +5.80% / 0.65 | 9468 / $10,346.16 / +4.38% / 0.42 | 6198 / $18,493.65 / +6.09% / 0.74 | 7318 / $24,624.33 / +7.04% / 0.98 | 7318 / $6,982.79 / +3.40% / 0.28 |
| część 1 | 2405 / $6,451.50 / +9.96% / 0.72 | 2088 / $8,250.51 / +11.81% / 1.01 | 2509 / $7,199.28 / +10.76% / 0.77 | 3101 / $4,200.31 / +7.23% / 0.47 | 2042 / $7,285.54 / +10.85% / 0.83 | 2405 / $9,399.33 / +12.88% / 1.05 | 2405 / $3,495.36 / +6.26% / 0.39 |
| część 2 | 2458 / $4,679.88 / +7.88% / 0.66 | 2164 / $3,581.98 / +6.40% / 0.54 | 2594 / $6,043.96 / +9.53% / 0.81 | 3179 / $3,242.67 / +5.91% / 0.46 | 2094 / $6,637.72 / +10.19% / 0.93 | 2458 / $7,669.49 / +11.27% / 1.07 | 2458 / $1,689.30 / +3.40% / 0.24 |
| część 3 | 2455 / $4,678.88 / +7.87% / 0.53 | 2134 / $2,253.32 / +4.36% / 0.28 | 2542 / $3,608.99 / +6.43% / 0.41 | 3188 / $2,903.18 / +5.39% / 0.35 | 2062 / $4,570.39 / +7.73% / 0.51 | 2455 / $7,555.51 / +11.13% / 0.86 | 2455 / $1,798.13 / +3.58% / 0.21 |
| ostatnie 10 lat | 2842 / $5,262.75 / +7.45% / 0.54 | 2498 / $2,408.89 / +4.01% / 0.27 | 2933 / $4,189.61 / +6.27% / 0.43 | 3689 / $2,908.64 / +4.69% / 0.31 | 2396 / $5,140.92 / +7.32% / 0.52 | 2842 / $8,611.74 / +10.53% / 0.89 | 2842 / $1,917.52 / +3.30% / 0.20 |

## Dane

| | liczba |
| --- | --- |
| na liście S&P 500 | 503 |
| użyte | 500 |
| za mało notowań (do 200 sesji) | 3 |
| brakuje (nie ma w pamięci podręcznej / nie pobrano) | 0 |

Za mało notowań: FDXF, HONA, VYLR.

Brakujące spółki: brak.

- S&P 500: 503 symboli (Wikipedia, lista z dnia pobrania).
- Dane: Yahoo (dzienne notowania i splity; dywidendy SPY); pamięć podręczna wspólna z backtest_gap.py i backtest_pead.py.

## Założenia i ograniczenia

- RSI(2) Wildera z cen zamknięcia (pierwsze średnie zysków i strat to zwykła średnia 2 pierwszych zmian, potem średnia wygładzana: (poprzednia x 1 + dzisiejsza) / 2). Bez strat RSI = 100. Średnie 200 i 5 dni to zwykłe średnie z zamknięć, z dniem bieżącym.
- Sygnał na zamknięciu sesji t: zamknięcie > średnia 200 dni i RSI(2) < 10. Filtr ceny (> 5 $) na zamknięciu t (Yahoo podaje ceny po splitach; cofnięto je o splity), średni obrót (cena x wolumen) z 50 sesji do t włącznie > 5 mln $.
- Wejście po cenie otwarcia t+1 (założenie: zlecenie trafia na aukcję otwarcia), wielkość pozycji na tej cenie. Wyjście na zamknięciu pierwszej sesji, w której zamknięcie jest powyżej średniej 5 dni (dzień wejścia liczy się jako pierwsza sesja), najpóźniej na zamknięciu 5. sesji. Bez stopu.
- Koszt 0,05% na stronę (spread i poślizg), bez prowizji i podatków, gotówka bez odsetek. Całe akcje, najwyżej $1,250.00 na pozycję, najwyżej 4 naraz, jedna pozycja na spółkę; przy nadmiarze sygnałów najniższe RSI(2). Pozycja sprzedana na zamknięciu zwalnia miejsce dopiero od następnej sesji.
- Ceny Yahoo bez korekty o dywidendy; dywidendy w trakcie transakcji nie są doliczane. SPY kup i trzymaj z dywidendami (reinwestowanymi).
- Sharpe: dzienne zwroty, razy pierwiastek z 252, stopa wolna od ryzyka 0. Trzy części okresu mają tyle samo sesji. Warunek Sharpe porównuje wartości bez zaokrąglenia.

Gotowe dla koordynatora
