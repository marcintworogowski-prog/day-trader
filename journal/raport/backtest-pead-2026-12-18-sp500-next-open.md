# Backtest dryf po wynikach (PEAD, S&P 500) 2026-12-18 (wejście: otwarcie R+1)

Pytanie: czy po pozytywnej niespodziance w wynikach (EPS co najmniej 10% ponad prognozę) kurs dalej rośnie przez 10 sesji (dryf po wynikach, PEAD)? Spółki z dzisiejszej listy S&P 500, historia wyników i dzienne notowania z Yahoo. Okres danych: 2000-01-04 do 2026-12-11 (od pierwszego dostępnego ogłoszenia, 2000-01-03). Tylko papier, bot i limity bez zmian. Wariant: tylko S&P 500, wejście po cenie otwarcia sesji R+1.

## Werdykt: NO-GO

- Sharpe w ostatnich 10 latach 0.35 nie jest lepszy niż SPY 0.80.

Warunki GO: łącznie co najmniej 300 transakcji, wynik po kosztach dodatni w każdej z trzech równych części okresu, Sharpe w ostatnich 10 latach lepszy niż SPY kup i trzymaj z dywidendami i obrót w żadnym miesiącu nie większy niż $108,000.00.

**Uwaga: błąd przeżywalności.** Listy spółek są dzisiejsze. Spółki, które w tym okresie zbankrutowały, zostały przejęte albo wypadły z indeksów, nie są w teście, a te, które dziś są w indeksach, w przeszłości zwykle rosły. To zawyża wynik, najbardziej we wczesnych latach.

## Wyniki (po kosztach)

### cały okres (2000-01-04 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 1983 | 56.0% | +0.67% | $16,131.29 | +5.50% | -20.71% | 0.60 |
| duże | 1983 | 56.0% | +0.67% | $16,131.29 | +5.50% | -20.71% | 0.60 |
| SPY kup i trzymaj (dywidendy) | | | | $33,821.64 | +7.91% | -55.20% | 0.49 |

### część 1 (2000-01-04 do 2008-12-24)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 596 | 57.2% | +1.15% | $8,212.41 | +11.44% | -20.71% | 0.81 |
| duże | 596 | 57.2% | +1.15% | $8,212.41 | +11.44% | -20.71% | 0.81 |
| SPY kup i trzymaj (dywidendy) | | | | -$1,532.35 | -4.00% | -50.77% | -0.08 |

### część 2 (2008-12-26 do 2017-12-14)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 673 | 55.7% | +0.54% | $4,658.56 | +7.61% | -19.74% | 0.58 |
| duże | 673 | 55.7% | +0.54% | $4,658.56 | +7.61% | -19.74% | 0.58 |
| SPY kup i trzymaj (dywidendy) | | | | $13,358.46 | +15.60% | -27.13% | 0.96 |

### część 3 (2017-12-15 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 714 | 55.3% | +0.39% | $3,260.32 | +5.74% | -28.47% | 0.37 |
| duże | 714 | 55.3% | +0.39% | $3,260.32 | +5.74% | -28.47% | 0.37 |
| SPY kup i trzymaj (dywidendy) | | | | $10,245.52 | +13.20% | -33.70% | 0.75 |

### ostatnie 10 lat (2016-12-12 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 791 | 56.0% | +0.38% | $3,378.44 | +5.30% | -27.95% | 0.35 |
| duże | 791 | 56.0% | +0.38% | $3,378.44 | +5.30% | -27.95% | 0.35 |
| SPY kup i trzymaj (dywidendy) | | | | $13,242.58 | +13.81% | -33.70% | 0.80 |

Wynik $, rocznie i obsunięcie: rachunek $5,000.00 na zamknięciu każdej sesji (bez reinwestowania). Sharpe: dzienny wynik $ / $5,000.00. Wiersz grupy to tylko jej transakcje z tego samego portfela (te same 4 miejsca). Transakcja należy do okresu według dnia wejścia; dolary według dnia, w którym powstały.

## Porównanie z SPY kup i trzymaj (z dywidendami)

| okres | reguła: rocznie | SPY: rocznie | reguła: Sharpe | SPY: Sharpe | reguła: obsunięcie | SPY: obsunięcie |
| --- | --- | --- | --- | --- | --- | --- |
| cały okres | +5.50% | +7.91% | 0.60 | 0.49 | -20.71% | -55.20% |
| część 1 | +11.44% | -4.00% | 0.81 | -0.08 | -20.71% | -50.77% |
| część 2 | +7.61% | +15.60% | 0.58 | 0.96 | -19.74% | -27.13% |
| część 3 | +5.74% | +13.20% | 0.37 | 0.75 | -28.47% | -33.70% |
| ostatnie 10 lat | +5.30% | +13.81% | 0.35 | 0.80 | -27.95% | -33.70% |

## Obrót miesięczny (kupno + sprzedaż)

| | wartość |
| --- | --- |
| średni | $14,824.82 |
| maksymalny | $23,100.94 (2017-08) |
| miesiące powyżej $108,000.00 | 0 z 324 |

## Sygnały

| | liczba |
| --- | --- |
| ogłoszenia z wynikiem | 46365 |
| bez prognozy albo |prognoza| < 0,05 $ | 1968 |
| niespodzianka poniżej 5% (najniższy próg) | 24214 |
| brak notowań w dniu R | 467 |
| cena lub obrót za niskie | 441 |
| sygnały (niespodzianka ≥ 10%) | 11964 |
| brak miejsca | 9971 |
| spółka już w portfelu | 0 |
| dane kończą się przed wyjściem | 3 |
| 1250 $ nie starcza na 1 akcję | 7 |
| transakcje | 1983 |
| - w tym grupa duże | 1983 |

## Wrażliwość (tylko informacyjnie, nie wpływa na werdykt)

Każda komórka: transakcje / wynik $ / rocznie / Sharpe.

| okres | główny wariant | koszty x0 | koszty x2 | trzymanie 5 | trzymanie 20 | trzymanie 40 | niespodzianka ≥ 5% | niespodzianka ≥ 20% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cały okres | 1983 / $16,131.29 / +5.50% / 0.60 | 1983 / $18,547.00 / +5.92% / 0.68 | 1983 / $13,723.00 / +5.02% / 0.51 | 3176 / $12,189.38 / +4.69% / 0.50 | 1181 / $18,156.48 / +5.86% / 0.59 | 631 / $15,868.18 / +5.45% / 0.48 | 2220 / $12,346.81 / +4.73% / 0.43 | 1517 / $9,224.48 / +3.96% / 0.38 |
| część 1 | 596 / $8,212.41 / +11.44% / 0.81 | 596 / $8,950.33 / +12.11% / 0.89 | 596 / $7,470.78 / +10.72% / 0.74 | 907 / $9,809.07 / +12.86% / 1.16 | 383 / $6,064.29 / +9.25% / 0.51 | 210 / $4,816.04 / +7.81% / 0.37 | 676 / $5,999.25 / +9.18% / 0.56 | 437 / $4,193.43 / +7.02% / 0.50 |
| część 2 | 673 / $4,658.56 / +7.61% / 0.58 | 673 / $5,486.73 / +8.61% / 0.69 | 673 / $3,837.59 / +6.55% / 0.48 | 1078 / $2,064.75 / +3.93% / 0.28 | 398 / $5,286.01 / +8.37% / 0.57 | 212 / $5,105.10 / +8.16% / 0.52 | 768 / $3,209.98 / +5.68% / 0.38 | 514 / $3,533.21 / +6.14% / 0.47 |
| część 3 | 714 / $3,260.32 / +5.74% / 0.37 | 714 / $4,109.94 / +6.90% / 0.46 | 714 / $2,414.63 / +4.48% / 0.27 | 1191 / $315.56 / +0.68% / 0.04 | 400 / $6,806.17 / +10.03% / 0.73 | 209 / $5,947.04 / +9.11% / 0.62 | 776 / $3,137.58 / +5.57% / 0.33 | 566 / $1,497.84 / +2.96% / 0.18 |
| ostatnie 10 lat | 791 / $3,378.44 / +5.30% / 0.35 | 791 / $4,321.37 / +6.42% / 0.45 | 791 / $2,439.44 / +4.05% / 0.26 | 1313 / -$311.90 / -0.64% / -0.03 | 445 / $7,125.47 / +9.26% / 0.71 | 233 / $6,458.39 / +8.64% / 0.63 | 861 / $3,679.41 / +5.67% / 0.36 | 619 / $898.26 / +1.67% / 0.10 |

## Dane

| grupa | na liście | użyte | bez historii wyników | za mało notowań | brakuje (nie pobrano) |
| --- | --- | --- | --- | --- | --- |
| duże | 503 | 503 | 0 | 0 | 0 |
| **razem** | 503 | 503 | 0 | 0 | 0 |

Bez historii wyników w Yahoo (żadnego ogłoszenia z faktycznym EPS): 0 spółek: brak.

Za mało notowań (do 50 sesji albo brak): brak.

Brakujące spółki (po 3 nieudanych próbach albo bez pliku w pamięci podręcznej): brak.

- S&P 500 (duże): 503 symboli.
- Dane: Yahoo (kalendarz wyników: data i godzina, prognoza i faktyczny EPS, niespodzianka %; dzienne notowania i splity; dywidendy SPY), listy z Wikipedii z dnia pobrania; pamięć podręczna wspólna z backtest_gap.py.

## Założenia i ograniczenia

- Historia wyników: strona kalendarza wyników Yahoo (ta sama, którą czyta yfinance `get_earnings_dates`), po 100 wierszy na stronę, wszystkie strony; Yahoo podaje zwykle ok. 27 lat (od 1999-2000 r.). Niespodzianka % z Yahoo (gdy jej brak: (faktyczny - prognoza) / |prognoza|).
- Dzień reakcji R: sesja ogłoszenia, gdy było przed 9:30 ET, inaczej następna sesja. Yahoo podaje tylko pełną godzinę ("9 AM" może znaczyć 9:45). Ogłoszenie o północy (12 AM, godzina nieznana) liczone jako po zamknięciu. Wejście po cenie otwarcia sesji R+1 (dzień po dniu reakcji), bez kosztu aukcji zamknięcia.
- Filtr ceny (> 5 $) na cenie zamknięcia z dnia R, wielkość pozycji na cenie otwarcia R+1 (Yahoo podaje ceny po splitach; cofnięto je o splity). Średni obrót z 50 sesji przed R (bez R). Wejście na otwarciu R+1 to założenie, że zlecenie trafia na aukcję otwarcia. Pozycja sprzedana na zamknięciu zwalnia miejsce dopiero od następnej sesji.
- Wyjście na zamknięciu R+10 (sesje spółki), bez stopu. Koszt na stronę: 0,05% (spread i poślizg), bez prowizji i podatków, gotówka bez odsetek. Całe akcje, najwyżej $1,250.00 na pozycję, najwyżej 4 naraz, jedna pozycja na spółkę.
- Ceny Yahoo bez korekty o dywidendy; dywidendy w trakcie transakcji nie są doliczane. SPY kup i trzymaj z dywidendami (reinwestowanymi).
- Sharpe: dzienne zwroty, razy pierwiastek z 252, stopa wolna od ryzyka 0. Trzy części okresu mają tyle samo sesji.

Gotowe dla koordynatora
