# Backtest dryf po wynikach (PEAD, S&P 500) 2026-12-18

Pytanie: czy po pozytywnej niespodziance w wynikach (EPS co najmniej 10% ponad prognozę) kurs dalej rośnie przez 10 sesji (dryf po wynikach, PEAD)? Spółki z dzisiejszej listy S&P 500, historia wyników i dzienne notowania z Yahoo. Okres danych: 2000-01-04 do 2026-12-11 (od pierwszego dostępnego ogłoszenia, 2000-01-03). Tylko papier, bot i limity bez zmian. Wariant: tylko S&P 500, wejście na zamknięciu dnia reakcji R.

## Werdykt: NO-GO

- Sharpe w ostatnich 10 latach 0.36 nie jest lepszy niż SPY 0.80.

Warunki GO: łącznie co najmniej 300 transakcji, wynik po kosztach dodatni w każdej z trzech równych części okresu, Sharpe w ostatnich 10 latach lepszy niż SPY kup i trzymaj z dywidendami i obrót w żadnym miesiącu nie większy niż $108,000.00.

**Uwaga: błąd przeżywalności.** Listy spółek są dzisiejsze. Spółki, które w tym okresie zbankrutowały, zostały przejęte albo wypadły z indeksów, nie są w teście, a te, które dziś są w indeksach, w przeszłości zwykle rosły. To zawyża wynik, najbardziej we wczesnych latach.

## Wyniki (po kosztach)

### cały okres (2000-01-04 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 1983 | 56.3% | +0.71% | $17,101.67 | +5.67% | -20.44% | 0.62 |
| duże | 1983 | 56.3% | +0.71% | $17,101.67 | +5.67% | -20.44% | 0.62 |
| SPY kup i trzymaj (dywidendy) | | | | $33,821.64 | +7.91% | -55.20% | 0.49 |

### część 1 (2000-01-04 do 2008-12-24)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 596 | 57.0% | +1.20% | $8,521.46 | +11.72% | -20.44% | 0.83 |
| duże | 596 | 57.0% | +1.20% | $8,521.46 | +11.72% | -20.44% | 0.83 |
| SPY kup i trzymaj (dywidendy) | | | | -$1,532.35 | -4.00% | -50.77% | -0.08 |

### część 2 (2008-12-26 do 2017-12-14)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 673 | 56.6% | +0.62% | $5,353.00 | +8.45% | -20.43% | 0.66 |
| duże | 673 | 56.6% | +0.62% | $5,353.00 | +8.45% | -20.43% | 0.66 |
| SPY kup i trzymaj (dywidendy) | | | | $13,358.46 | +15.60% | -27.13% | 0.96 |

### część 3 (2017-12-15 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 714 | 55.5% | +0.38% | $3,227.20 | +5.70% | -30.15% | 0.35 |
| duże | 714 | 55.5% | +0.38% | $3,227.20 | +5.70% | -30.15% | 0.35 |
| SPY kup i trzymaj (dywidendy) | | | | $10,245.52 | +13.20% | -33.70% | 0.75 |

### ostatnie 10 lat (2016-12-12 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 791 | 56.4% | +0.39% | $3,459.99 | +5.40% | -29.10% | 0.36 |
| duże | 791 | 56.4% | +0.39% | $3,459.99 | +5.40% | -29.10% | 0.36 |
| SPY kup i trzymaj (dywidendy) | | | | $13,242.58 | +13.81% | -33.70% | 0.80 |

Wynik $, rocznie i obsunięcie: rachunek $5,000.00 na zamknięciu każdej sesji (bez reinwestowania). Sharpe: dzienny wynik $ / $5,000.00. Wiersz grupy to tylko jej transakcje z tego samego portfela (te same 4 miejsca). Transakcja należy do okresu według dnia wejścia; dolary według dnia, w którym powstały.

## Porównanie z SPY kup i trzymaj (z dywidendami)

| okres | reguła: rocznie | SPY: rocznie | reguła: Sharpe | SPY: Sharpe | reguła: obsunięcie | SPY: obsunięcie |
| --- | --- | --- | --- | --- | --- | --- |
| cały okres | +5.67% | +7.91% | 0.62 | 0.49 | -20.44% | -55.20% |
| część 1 | +11.72% | -4.00% | 0.83 | -0.08 | -20.44% | -50.77% |
| część 2 | +8.45% | +15.60% | 0.66 | 0.96 | -20.43% | -27.13% |
| część 3 | +5.70% | +13.20% | 0.35 | 0.75 | -30.15% | -33.70% |
| ostatnie 10 lat | +5.40% | +13.81% | 0.36 | 0.80 | -29.10% | -33.70% |

## Obrót miesięczny (kupno + sprzedaż)

| | wartość |
| --- | --- |
| średni | $14,824.18 |
| maksymalny | $24,321.53 (2017-08) |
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
| cały okres | 1983 / $17,101.67 / +5.67% / 0.62 | 1983 / $19,545.01 / +6.08% / 0.71 | 1983 / $14,703.85 / +5.22% / 0.53 | 3176 / $14,655.52 / +5.21% / 0.58 | 1181 / $18,118.23 / +5.85% / 0.58 | 631 / $16,167.57 / +5.50% / 0.49 | 2220 / $13,480.20 / +4.97% / 0.46 | 1517 / $10,609.06 / +4.32% / 0.43 |
| część 1 | 596 / $8,521.46 / +11.72% / 0.83 | 596 / $9,282.55 / +12.41% / 0.90 | 596 / $7,787.81 / +11.03% / 0.76 | 907 / $10,074.99 / +13.08% / 1.17 | 383 / $5,696.31 / +8.84% / 0.48 | 210 / $4,760.31 / +7.74% / 0.36 | 676 / $6,307.09 / +9.52% / 0.57 | 437 / $4,717.42 / +7.68% / 0.55 |
| część 2 | 673 / $5,353.00 / +8.45% / 0.66 | 673 / $6,183.73 / +9.39% / 0.76 | 673 / $4,529.99 / +7.45% / 0.55 | 1078 / $2,792.27 / +5.07% / 0.36 | 398 / $5,226.72 / +8.30% / 0.56 | 212 / $5,375.21 / +8.48% / 0.54 | 768 / $3,661.43 / +6.32% / 0.42 | 514 / $3,896.18 / +6.63% / 0.51 |
| część 3 | 714 / $3,227.20 / +5.70% / 0.35 | 714 / $4,078.73 / +6.86% / 0.45 | 714 / $2,386.05 / +4.43% / 0.26 | 1191 / $1,788.27 / +3.46% / 0.21 | 400 / $7,195.20 / +10.42% / 0.76 | 209 / $6,032.05 / +9.20% / 0.62 | 776 / $3,511.68 / +6.10% / 0.36 | 566 / $1,995.46 / +3.81% / 0.23 |
| ostatnie 10 lat | 791 / $3,459.99 / +5.40% / 0.36 | 791 / $4,404.88 / +6.52% / 0.45 | 791 / $2,524.71 / +4.17% / 0.26 | 1313 / $1,170.73 / +2.13% / 0.13 | 445 / $7,533.32 / +9.62% / 0.74 | 233 / $6,620.98 / +8.80% / 0.63 | 861 / $3,999.92 / +6.05% / 0.38 | 619 / $1,526.78 / +2.70% / 0.17 |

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
- Dzień reakcji R: sesja ogłoszenia, gdy było przed 9:30 ET, inaczej następna sesja. Yahoo podaje tylko pełną godzinę ("9 AM" może znaczyć 9:45); wtedy wejście i tak jest na zamknięciu, już po wiadomości. Ogłoszenie o północy (12 AM, godzina nieznana) liczone jako po zamknięciu, żeby nie kupować przed wiadomością.
- Filtr ceny (> 5 $) i wielkość pozycji na cenie z dnia R (Yahoo podaje ceny po splitach; cofnięto je o splity). Średni obrót z 50 sesji przed R (bez R). Wejście na zamknięciu R to założenie, że zlecenie trafia na aukcję zamknięcia.
- Wyjście na zamknięciu R+10 (sesje spółki), bez stopu. Koszt na stronę: 0,05% (spread i poślizg), bez prowizji i podatków, gotówka bez odsetek. Całe akcje, najwyżej $1,250.00 na pozycję, najwyżej 4 naraz, jedna pozycja na spółkę.
- Ceny Yahoo bez korekty o dywidendy; dywidendy w trakcie transakcji nie są doliczane. SPY kup i trzymaj z dywidendami (reinwestowanymi).
- Sharpe: dzienne zwroty, razy pierwiastek z 252, stopa wolna od ryzyka 0. Trzy części okresu mają tyle samo sesji.

Gotowe dla koordynatora
