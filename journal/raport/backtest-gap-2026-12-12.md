# Backtest luka w górę (S&P 1500) 2026-12-12

Pytanie: czy luka w górę (otwarcie co najmniej 4% nad poprzednim zamknięciem) na dużym wolumenie, z zamknięciem w górnej połowie dnia, daje przewagę w ciągu następnych 10 sesji? Spółki z dzisiejszych list S&P 500, S&P 400 i S&P 600, dzienne notowania z Yahoo, 2000-01-03 do 2026-12-11. Tylko papier, bot i limity bez zmian.

## Werdykt: NO-GO

- Wynik po kosztach nie jest dodatni w: 2019-dziś.
- Sharpe w ostatnich 10 latach 0.10 nie jest lepszy niż SPY 0.80.

Warunki GO: łącznie co najmniej 300 transakcji, wynik po kosztach dodatni w każdym z okresów 2000-2009, 2010-2018, 2019-dziś i Sharpe w ostatnich 10 latach lepszy niż SPY kup i trzymaj z dywidendami.

**Uwaga: błąd przeżywalności.** Listy spółek są dzisiejsze. Spółki, które w latach 2000-2026 zbankrutowały, zostały przejęte albo wypadły z indeksów, nie są w teście, a te, które dziś są w indeksach, w przeszłości zwykle rosły. To zawyża wynik, najbardziej we wczesnych latach i w grupie małych spółek.

## Wyniki (po kosztach)

### cały okres (2000-01-04 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | średnio R | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 2671 | 43.4% | -0.07% | -0.00 | -$1,902.57 | -1.76% | -74.80% | 0.04 |
| duże | 1043 | 43.5% | +0.18% | +0.01 | $2,430.70 | +1.48% | -51.29% | 0.18 |
| średnie | 744 | 44.8% | +0.15% | +0.02 | $1,534.98 | +1.00% | -32.77% | 0.15 |
| małe | 884 | 42.0% | -0.55% | -0.04 | -$5,868.25 | brak | -121.90% | -0.14 |
| SPY kup i trzymaj (dywidendy) | | | | | $33,821.64 | +7.91% | -55.20% | 0.49 |

### 2000-2009 (2000-01-04 do 2009-12-31)

| | transakcje | % zyskownych | średnio % | średnio R | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 884 | 43.3% | +0.08% | +0.02 | $700.99 | +1.32% | -48.33% | 0.17 |
| duże | 423 | 42.1% | -0.16% | -0.01 | -$805.29 | -1.74% | -51.24% | -0.02 |
| średnie | 237 | 42.2% | +0.23% | -0.00 | $557.40 | +1.06% | -28.29% | 0.15 |
| małe | 224 | 46.9% | +0.38% | +0.09 | $948.88 | +1.75% | -16.52% | 0.22 |
| SPY kup i trzymaj (dywidendy) | | | | | -$437.10 | -0.91% | -55.20% | 0.07 |

### 2010-2018 (2010-01-04 do 2018-12-31)

| | transakcje | % zyskownych | średnio % | średnio R | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 885 | 45.4% | +0.08% | -0.00 | $1,208.91 | +2.44% | -37.03% | 0.22 |
| duże | 374 | 43.3% | +0.06% | -0.04 | $391.53 | +0.84% | -20.37% | 0.14 |
| średnie | 258 | 51.6% | +0.97% | +0.13 | $3,177.08 | +5.62% | -15.53% | 0.67 |
| małe | 253 | 42.3% | -0.79% | -0.07 | -$2,359.70 | -6.85% | -52.85% | -0.39 |
| SPY kup i trzymaj (dywidendy) | | | | | $8,444.00 | +11.62% | -19.34% | 0.81 |

### 2019-dziś (2019-01-02 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | średnio R | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 902 | 41.4% | -0.37% | -0.02 | -$3,812.47 | -16.55% | -87.82% | -0.07 |
| duże | 246 | 46.3% | +0.93% | +0.13 | $2,844.46 | +5.83% | -23.15% | 0.53 |
| średnie | 249 | 40.2% | -0.78% | -0.07 | -$2,199.49 | -7.04% | -54.13% | -0.39 |
| małe | 407 | 39.1% | -0.91% | -0.08 | -$4,457.43 | -24.39% | -101.26% | 0.13 |
| SPY kup i trzymaj (dywidendy) | | | | | $10,821.38 | +15.60% | -33.70% | 0.85 |

### ostatnie 10 lat (2016-12-12 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | średnio R | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 1112 | 41.8% | -0.33% | -0.02 | -$4,353.41 | -18.49% | -95.91% | 0.10 |
| duże | 319 | 46.1% | +0.69% | +0.09 | $2,708.49 | +4.42% | -23.70% | 0.43 |
| średnie | 312 | 41.0% | -0.60% | -0.06 | -$2,210.42 | -5.67% | -54.23% | -0.33 |
| małe | 481 | 39.5% | -0.83% | -0.06 | -$4,851.48 | -29.64% | -108.25% | -0.32 |
| SPY kup i trzymaj (dywidendy) | | | | | $13,242.58 | +13.81% | -33.70% | 0.80 |

Wynik $, rocznie, obsunięcie i Sharpe: wartość rachunku $5,000.00 na zamknięciu każdej sesji (bez reinwestowania). Wiersz grupy to tylko jej transakcje z tego samego portfela (te same 4 miejsca). Transakcja należy do okresu według dnia wejścia; dolary według dnia, w którym powstały.

## Porównanie z SPY kup i trzymaj (z dywidendami)

| okres | reguła: rocznie | SPY: rocznie | reguła: Sharpe | SPY: Sharpe | reguła: obsunięcie | SPY: obsunięcie |
| --- | --- | --- | --- | --- | --- | --- |
| cały okres | -1.76% | +7.91% | 0.04 | 0.49 | -74.80% | -55.20% |
| 2000-2009 | +1.32% | -0.91% | 0.17 | 0.07 | -48.33% | -55.20% |
| 2010-2018 | +2.44% | +11.62% | 0.22 | 0.81 | -37.03% | -19.34% |
| 2019-dziś | -16.55% | +15.60% | -0.07 | 0.85 | -87.82% | -33.70% |
| ostatnie 10 lat | -18.49% | +13.81% | 0.10 | 0.80 | -95.91% | -33.70% |

## Sygnały i wyjścia

| | liczba |
| --- | --- |
| sygnały | 6753 |
| brak miejsca | 4050 |
| spółka już w portfelu | 22 |
| dane kończą się przed wyjściem | 7 |
| 1250 $ nie starcza na 1 akcję | 3 |
| transakcje | 2671 |
| - wyjście: zamknięcie D+10 | 1568 |
| - wyjście: stop | 971 |
| - wyjście: luka pod stop | 132 |
| - w tym grupa duże | 1043 |
| - w tym grupa średnie | 744 |
| - w tym grupa małe | 884 |

## Wrażliwość (tylko informacyjnie, nie wpływa na werdykt)

Każda komórka: transakcje / wynik $ / rocznie / Sharpe.

| okres | główny wariant | koszty x0 | koszty x2 | wyjście po 5 sesjach | wyjście po 20 sesjach |
| --- | --- | --- | --- | --- | --- |
| cały okres | 2671 / -$1,902.57 / -1.76% / 0.04 | 2669 / $5,661.53 / +2.85% / 0.26 | 2671 / -$9,293.53 / brak / -0.21 | 3778 / -$9,665.94 / brak / 0.03 | 1828 / $4,407.86 / +2.37% / 0.22 |
| 2000-2009 | 884 / $700.99 / +1.32% / 0.17 | 884 / $2,904.41 / +4.69% / 0.33 | 884 / -$1,505.71 / -3.52% / 0.00 | 1186 / -$613.39 / -1.30% / 0.04 | 642 / $1,522.20 / +2.70% / 0.25 |
| 2010-2018 | 885 / $1,208.91 / +2.44% / 0.22 | 885 / $3,538.30 / +6.13% / 0.44 | 885 / -$1,120.85 / -2.78% / -0.00 | 1256 / -$889.81 / -2.15% / -0.02 | 594 / $356.52 / +0.77% / 0.14 |
| 2019-dziś | 902 / -$3,812.47 / -16.55% / -0.07 | 900 / -$781.18 / -2.12% / 0.10 | 902 / -$6,666.96 / brak / -0.35 | 1336 / -$8,162.73 / brak / -0.28 | 592 / $2,529.13 / +5.29% / 0.32 |
| ostatnie 10 lat | 1112 / -$4,353.41 / -18.49% / 0.10 | 1110 / -$708.10 / -1.51% / 0.10 | 1112 / -$7,812.76 / brak / -0.18 | 1654 / -$8,934.31 / brak / -0.23 | 733 / $2,648.15 / +4.34% / 0.29 |

## Dane

| grupa | na liście | użyte | za mało danych w Yahoo | brakuje (nie pobrano) |
| --- | --- | --- | --- | --- |
| duże | 503 | 503 | 0 | 0 |
| średnie | 399 | 399 | 0 | 0 |
| małe | 596 | 586 | 10 | 0 |
| **razem** | 1498 | 1488 | 10 | 0 |

Za mało danych w Yahoo (do 50 sesji od 2000 r. albo brak notowań): ACA, DV, HLX, HZO, INDV, LXP, OGN, PCRX, QRVO, RAMP.

Brakujące spółki (po 3 nieudanych próbach albo bez pliku w pamięci podręcznej): brak.

- S&P 500 (duże): 503 symboli.
- S&P 400 (średnie): 399 symboli.
- S&P 600 (małe): 601 symboli, 5 już na wcześniejszej liście (zostają w grupie średnie): CORT, EAT, FORM, GKOS, PAYC.
- Dane: Yahoo (dzienne open, high, low, close, volume, splity, dywidendy SPY), listy z Wikipedii z dnia pobrania; pamięć podręczna w repo/cache.

## Założenia i ograniczenia

- Filtr ceny (> 5 $) i wielkość pozycji liczone na cenie z dnia transakcji (Yahoo podaje ceny po splitach; cofnięto je o splity). Obrót i wolumen względny nie zależą od splitów.
- Średnie z 50 sesji przed dniem D (bez dnia D). Sygnał i wejście na zamknięciu D to założenie, że zlecenie trafia na aukcję zamknięcia; w praktyce trzeba je złożyć przed 15:50 ET, gdy wolumen dnia nie jest jeszcze pełny.
- Stop sprawdzany na dziennym minimum: przy otwarciu pod stopem wyjście po otwarciu, inaczej dokładnie po stopie (bez poślizgu ponad koszt). Gdy w jednym dniu cena dotknie stopu, nie wiadomo, co było pierwsze; stop ma pierwszeństwo.
- Koszt na stronę: duże 0,05%, średnie 0,10%, małe 0,20% (spread i poślizg), bez prowizji i podatków, gotówka bez odsetek. Całe akcje, najwyżej $1,250.00 na pozycję, najwyżej 4 naraz, jedna pozycja na spółkę.
- Ceny Yahoo bez korekty o dywidendy; dywidendy w trakcie transakcji nie są doliczane. SPY kup i trzymaj z dywidendami (reinwestowanymi).
- Sharpe: dzienne zwroty rachunku, razy pierwiastek z 252, stopa wolna od ryzyka 0.

Gotowe dla koordynatora
