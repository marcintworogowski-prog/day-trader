# Backtest dryf po wynikach (PEAD, S&P 500 + 400) 2026-12-12

Pytanie: czy po pozytywnej niespodziance w wynikach (EPS co najmniej 10% ponad prognozę) kurs dalej rośnie przez 10 sesji (dryf po wynikach, PEAD)? Spółki z dzisiejszych list S&P 500 i S&P 400, historia wyników i dzienne notowania z Yahoo. Okres danych: 2000-01-04 do 2026-12-11 (od pierwszego dostępnego ogłoszenia, 2000-01-03). Tylko papier, bot i limity bez zmian.

## Werdykt: NO-GO

- Sharpe w ostatnich 10 latach 0.56 nie jest lepszy niż SPY 0.80.

Warunki GO: łącznie co najmniej 300 transakcji, wynik po kosztach dodatni w każdej z trzech równych części okresu, Sharpe w ostatnich 10 latach lepszy niż SPY kup i trzymaj z dywidendami i obrót w żadnym miesiącu nie większy niż $108,000.00.

**Uwaga: błąd przeżywalności.** Listy spółek są dzisiejsze. Spółki, które w tym okresie zbankrutowały, zostały przejęte albo wypadły z indeksów, nie są w teście, a te, które dziś są w indeksach, w przeszłości zwykle rosły. To zawyża wynik, najbardziej we wczesnych latach i w grupie średnich spółek.

## Wyniki (po kosztach)

### cały okres (2000-01-04 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 2184 | 55.9% | +0.82% | $21,644.93 | +6.41% | -22.14% | 0.70 |
| duże | 1315 | 59.3% | +1.15% | $18,335.04 | +5.89% | -21.47% | 0.87 |
| średnie | 869 | 50.6% | +0.31% | $3,309.88 | +1.90% | -26.47% | 0.18 |
| SPY kup i trzymaj (dywidendy) | | | | $33,821.64 | +7.91% | -55.20% | 0.49 |

### część 1 (2000-01-04 do 2008-12-24)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 649 | 57.9% | +1.22% | $9,388.47 | +12.50% | -22.14% | 0.86 |
| duże | 447 | 59.3% | +1.33% | $7,056.06 | +10.30% | -21.47% | 0.84 |
| średnie | 202 | 55.0% | +0.97% | $2,332.42 | +4.36% | -19.51% | 0.44 |
| SPY kup i trzymaj (dywidendy) | | | | -$1,532.35 | -4.00% | -50.77% | -0.08 |

### część 2 (2008-12-26 do 2017-12-14)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 748 | 54.7% | +0.64% | $6,182.23 | +9.39% | -23.52% | 0.65 |
| duże | 456 | 58.1% | +0.86% | $5,051.37 | +8.09% | -14.58% | 0.81 |
| średnie | 292 | 49.3% | +0.31% | $1,130.86 | +2.30% | -21.94% | 0.21 |
| SPY kup i trzymaj (dywidendy) | | | | $13,358.46 | +15.60% | -27.13% | 0.96 |

### część 3 (2017-12-15 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 787 | 55.3% | +0.66% | $6,074.22 | +9.25% | -32.12% | 0.58 |
| duże | 412 | 60.7% | +1.29% | $6,227.62 | +9.41% | -15.86% | 1.01 |
| średnie | 375 | 49.3% | -0.03% | -$153.39 | -0.35% | -40.85% | -0.02 |
| SPY kup i trzymaj (dywidendy) | | | | $10,245.52 | +13.20% | -33.70% | 0.75 |

### ostatnie 10 lat (2016-12-12 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 869 | 55.7% | +0.64% | $6,362.63 | +8.55% | -30.82% | 0.56 |
| duże | 458 | 61.4% | +1.19% | $6,367.77 | +8.56% | -15.50% | 0.96 |
| średnie | 411 | 49.4% | +0.02% | -$5.15 | -0.01% | -39.92% | -0.00 |
| SPY kup i trzymaj (dywidendy) | | | | $13,242.58 | +13.81% | -33.70% | 0.80 |

Wynik $, rocznie i obsunięcie: rachunek $5,000.00 na zamknięciu każdej sesji (bez reinwestowania). Sharpe: dzienny wynik $ / $5,000.00. Wiersz grupy to tylko jej transakcje z tego samego portfela (te same 4 miejsca). Transakcja należy do okresu według dnia wejścia; dolary według dnia, w którym powstały.

## Porównanie z SPY kup i trzymaj (z dywidendami)

| okres | reguła: rocznie | SPY: rocznie | reguła: Sharpe | SPY: Sharpe | reguła: obsunięcie | SPY: obsunięcie |
| --- | --- | --- | --- | --- | --- | --- |
| cały okres | +6.41% | +7.91% | 0.70 | 0.49 | -22.14% | -55.20% |
| część 1 | +12.50% | -4.00% | 0.86 | -0.08 | -22.14% | -50.77% |
| część 2 | +9.39% | +15.60% | 0.65 | 0.96 | -23.52% | -27.13% |
| część 3 | +9.25% | +13.20% | 0.58 | 0.75 | -32.12% | -33.70% |
| ostatnie 10 lat | +8.55% | +13.81% | 0.56 | 0.80 | -30.82% | -33.70% |

## Obrót miesięczny (kupno + sprzedaż)

| | wartość |
| --- | --- |
| średni | $16,430.40 |
| maksymalny | $26,777.74 (2017-08) |
| miesiące powyżej $108,000.00 | 0 z 324 |

## Sygnały

| | liczba |
| --- | --- |
| ogłoszenia z wynikiem | 78277 |
| bez prognozy albo |prognoza| < 0,05 $ | 3540 |
| niespodzianka poniżej 5% (najniższy próg) | 39347 |
| brak notowań w dniu R | 886 |
| cena lub obrót za niskie | 2069 |
| sygnały (niespodzianka ≥ 10%) | 21435 |
| brak miejsca | 19240 |
| spółka już w portfelu | 0 |
| dane kończą się przed wyjściem | 7 |
| 1250 $ nie starcza na 1 akcję | 4 |
| transakcje | 2184 |
| - w tym grupa duże | 1315 |
| - w tym grupa średnie | 869 |

## Wrażliwość (tylko informacyjnie, nie wpływa na werdykt)

Każda komórka: transakcje / wynik $ / rocznie / Sharpe.

| okres | główny wariant | koszty x0 | koszty x2 | trzymanie 5 | trzymanie 20 | trzymanie 40 | niespodzianka ≥ 5% | niespodzianka ≥ 20% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cały okres | 2184 / $21,644.93 / +6.41% / 0.70 | 2184 / $25,400.13 / +6.93% / 0.82 | 2184 / $17,933.05 / +5.82% / 0.58 | 3680 / $15,559.03 / +5.39% / 0.55 | 1240 / $17,585.95 / +5.76% / 0.51 | 644 / $14,098.14 / +5.10% / 0.40 | 2380 / $22,615.09 / +6.55% / 0.70 | 1808 / $10,628.36 / +4.32% / 0.37 |
| część 1 | 649 / $9,388.47 / +12.50% / 0.86 | 649 / $10,451.47 / +13.40% / 0.95 | 649 / $8,339.90 / +11.55% / 0.76 | 1044 / $11,450.79 / +14.19% / 1.23 | 401 / $6,359.61 / +9.57% / 0.49 | 212 / $2,236.41 / +4.21% / 0.17 | 737 / $11,987.89 / +14.60% / 1.02 | 498 / $4,793.03 / +7.78% / 0.51 |
| część 2 | 748 / $6,182.23 / +9.39% / 0.65 | 748 / $7,463.78 / +10.72% / 0.78 | 748 / $4,909.95 / +7.92% / 0.52 | 1244 / $2,691.27 / +4.92% / 0.30 | 419 / $5,804.61 / +8.97% / 0.56 | 216 / $5,861.55 / +9.03% / 0.53 | 816 / $5,563.97 / +8.69% / 0.57 | 612 / $4,647.44 / +7.60% / 0.53 |
| część 3 | 787 / $6,074.22 / +9.25% / 0.58 | 787 / $7,484.88 / +10.71% / 0.71 | 787 / $4,683.20 / +7.63% / 0.44 | 1392 / $1,416.96 / +2.81% / 0.14 | 420 / $5,421.73 / +8.51% / 0.50 | 216 / $6,000.17 / +9.17% / 0.55 | 827 / $5,063.23 / +8.09% / 0.47 | 698 / $1,187.88 / +2.40% / 0.11 |
| ostatnie 10 lat | 869 / $6,362.63 / +8.55% / 0.56 | 869 / $7,918.61 / +9.95% / 0.70 | 869 / $4,826.36 / +6.99% / 0.43 | 1534 / $974.95 / +1.80% / 0.09 | 467 / $5,914.96 / +8.12% / 0.51 | 239 / $6,302.32 / +8.49% / 0.54 | 914 / $6,001.26 / +8.20% / 0.52 | 763 / $1,148.92 / +2.09% / 0.10 |

## Dane

| grupa | na liście | użyte | bez historii wyników | za mało notowań | brakuje (nie pobrano) |
| --- | --- | --- | --- | --- | --- |
| duże | 503 | 503 | 0 | 0 | 0 |
| średnie | 399 | 399 | 0 | 0 | 0 |
| **razem** | 902 | 902 | 0 | 0 | 0 |

Bez historii wyników w Yahoo (żadnego ogłoszenia z faktycznym EPS): 0 spółek: brak.

Za mało notowań (do 50 sesji albo brak): brak.

Brakujące spółki (po 3 nieudanych próbach albo bez pliku w pamięci podręcznej): brak.

- S&P 500 (duże): 503 symboli.
- S&P 400 (średnie): 399 symboli.
- Dane: Yahoo (kalendarz wyników: data i godzina, prognoza i faktyczny EPS, niespodzianka %; dzienne notowania i splity; dywidendy SPY), listy z Wikipedii z dnia pobrania; pamięć podręczna wspólna z backtest_gap.py.

## Założenia i ograniczenia

- Historia wyników: strona kalendarza wyników Yahoo (ta sama, którą czyta yfinance `get_earnings_dates`), po 100 wierszy na stronę, wszystkie strony; Yahoo podaje zwykle ok. 27 lat (od 1999-2000 r.). Niespodzianka % z Yahoo (gdy jej brak: (faktyczny - prognoza) / |prognoza|).
- Dzień reakcji R: sesja ogłoszenia, gdy było przed 9:30 ET, inaczej następna sesja. Yahoo podaje tylko pełną godzinę ("9 AM" może znaczyć 9:45); wtedy wejście i tak jest na zamknięciu, już po wiadomości. Ogłoszenie o północy (12 AM, godzina nieznana) liczone jako po zamknięciu, żeby nie kupować przed wiadomością.
- Filtr ceny (> 5 $) i wielkość pozycji na cenie z dnia R (Yahoo podaje ceny po splitach; cofnięto je o splity). Średni obrót z 50 sesji przed R (bez R). Wejście na zamknięciu R to założenie, że zlecenie trafia na aukcję zamknięcia.
- Wyjście na zamknięciu R+10 (sesje spółki), bez stopu. Koszt na stronę: duże 0,05%, średnie 0,10% (spread i poślizg), bez prowizji i podatków, gotówka bez odsetek. Całe akcje, najwyżej $1,250.00 na pozycję, najwyżej 4 naraz, jedna pozycja na spółkę.
- Ceny Yahoo bez korekty o dywidendy; dywidendy w trakcie transakcji nie są doliczane. SPY kup i trzymaj z dywidendami (reinwestowanymi).
- Sharpe: dzienne zwroty, razy pierwiastek z 252, stopa wolna od ryzyka 0. Trzy części okresu mają tyle samo sesji.

Gotowe dla koordynatora
