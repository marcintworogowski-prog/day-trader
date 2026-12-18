# Backtest dryf po wynikach (PEAD, S&P 500) 2026-12-18 (wejście: otwarcie R+1) (z potwierdzeniem)

Pytanie: czy po pozytywnej niespodziance w wynikach (EPS co najmniej 10% ponad prognozę) kurs dalej rośnie przez 10 sesji (dryf po wynikach, PEAD)? Spółki z dzisiejszej listy S&P 500, historia wyników i dzienne notowania z Yahoo. Okres danych: 2000-01-04 do 2026-12-11 (od pierwszego dostępnego ogłoszenia, 2000-01-03). Tylko papier, bot i limity bez zmian. Wariant: tylko S&P 500, wejście po cenie otwarcia sesji R+1, z potwierdzeniem w dniu R (zamknięcie co najmniej +2% wobec poprzedniej sesji i obrót co najmniej 1,5x średniej z 50 sesji przed R); osobny portfel.

## Werdykt: NO-GO

- Sharpe w ostatnich 10 latach 0.52 nie jest lepszy niż SPY 0.80.

Warunki GO: łącznie co najmniej 300 transakcji, wynik po kosztach dodatni w każdej z trzech równych części okresu, Sharpe w ostatnich 10 latach lepszy niż SPY kup i trzymaj z dywidendami i obrót w żadnym miesiącu nie większy niż $108,000.00.

**Uwaga: błąd przeżywalności.** Listy spółek są dzisiejsze. Spółki, które w tym okresie zbankrutowały, zostały przejęte albo wypadły z indeksów, nie są w teście, a te, które dziś są w indeksach, w przeszłości zwykle rosły. To zawyża wynik, najbardziej we wczesnych latach.

## Wyniki (po kosztach)

### cały okres (2000-01-04 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 1562 | 57.7% | +0.77% | $14,239.72 | +5.13% | -17.86% | 0.62 |
| duże | 1562 | 57.7% | +0.77% | $14,239.72 | +5.13% | -17.86% | 0.62 |
| SPY kup i trzymaj (dywidendy) | | | | $33,821.64 | +7.91% | -55.20% | 0.49 |

### część 1 (2000-01-04 do 2008-12-24)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 429 | 60.8% | +1.22% | $6,240.72 | +9.45% | -17.86% | 0.77 |
| duże | 429 | 60.8% | +1.22% | $6,240.72 | +9.45% | -17.86% | 0.77 |
| SPY kup i trzymaj (dywidendy) | | | | -$1,532.35 | -4.00% | -50.77% | -0.08 |

### część 2 (2008-12-26 do 2017-12-14)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 551 | 57.5% | +0.67% | $4,636.35 | +7.59% | -19.09% | 0.66 |
| duże | 551 | 57.5% | +0.67% | $4,636.35 | +7.59% | -19.09% | 0.66 |
| SPY kup i trzymaj (dywidendy) | | | | $13,358.46 | +15.60% | -27.13% | 0.96 |

### część 3 (2017-12-15 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 582 | 55.7% | +0.53% | $3,362.64 | +5.89% | -27.40% | 0.44 |
| duże | 582 | 55.7% | +0.53% | $3,362.64 | +5.89% | -27.40% | 0.44 |
| SPY kup i trzymaj (dywidendy) | | | | $10,245.52 | +13.20% | -33.70% | 0.75 |

### ostatnie 10 lat (2016-12-12 do 2026-12-11)

| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **łącznie** | 646 | 57.1% | +0.59% | $4,263.50 | +6.36% | -23.55% | 0.52 |
| duże | 646 | 57.1% | +0.59% | $4,263.50 | +6.36% | -23.55% | 0.52 |
| SPY kup i trzymaj (dywidendy) | | | | $13,242.58 | +13.81% | -33.70% | 0.80 |

Wynik $, rocznie i obsunięcie: rachunek $5,000.00 na zamknięciu każdej sesji (bez reinwestowania). Sharpe: dzienny wynik $ / $5,000.00. Wiersz grupy to tylko jej transakcje z tego samego portfela (te same 4 miejsca). Transakcja należy do okresu według dnia wejścia; dolary według dnia, w którym powstały.

## Porównanie z SPY kup i trzymaj (z dywidendami)

| okres | reguła: rocznie | SPY: rocznie | reguła: Sharpe | SPY: Sharpe | reguła: obsunięcie | SPY: obsunięcie |
| --- | --- | --- | --- | --- | --- | --- |
| cały okres | +5.13% | +7.91% | 0.62 | 0.49 | -17.86% | -55.20% |
| część 1 | +9.45% | -4.00% | 0.77 | -0.08 | -17.86% | -50.77% |
| część 2 | +7.59% | +15.60% | 0.66 | 0.96 | -19.09% | -27.13% |
| część 3 | +5.89% | +13.20% | 0.44 | 0.75 | -27.40% | -33.70% |
| ostatnie 10 lat | +6.36% | +13.81% | 0.52 | 0.80 | -23.55% | -33.70% |

## Obrót miesięczny (kupno + sprzedaż)

| | wartość |
| --- | --- |
| średni | $11,634.36 |
| maksymalny | $21,678.73 (2017-08) |
| miesiące powyżej $108,000.00 | 0 z 324 |

## Sygnały

| | liczba |
| --- | --- |
| ogłoszenia z wynikiem | 46365 |
| bez prognozy albo |prognoza| < 0,05 $ | 1968 |
| niespodzianka poniżej 5% (najniższy próg) | 24214 |
| brak notowań w dniu R | 467 |
| cena lub obrót za niskie | 441 |
| brak potwierdzenia w dniu R (+2% i obrót 1,5x) | 11806 |
| sygnały (niespodzianka ≥ 10%) | 4944 |
| brak miejsca | 3371 |
| spółka już w portfelu | 0 |
| dane kończą się przed wyjściem | 1 |
| 1250 $ nie starcza na 1 akcję | 10 |
| transakcje | 1562 |
| - w tym grupa duże | 1562 |

## Wybrane spółki (tylko informacyjnie, nie wpływa na werdykt)

| spółka | transakcje | średnio % |
| --- | --- | --- |
| TSLA | 1 | +11.62% |
| NVDA | 0 | brak |
| AAPL | 0 | brak |
| MSFT | 3 | +5.10% |
| AMZN | 1 | -5.71% |
| META | 1 | -3.75% |
| GOOGL | 5 | +3.42% |

Transakcje głównego wariantu (cały okres), średni wynik % po kosztach.

## Wrażliwość (tylko informacyjnie, nie wpływa na werdykt)

Każda komórka: transakcje / wynik $ / rocznie / Sharpe.

| okres | główny wariant | koszty x0 | koszty x2 | trzymanie 5 | trzymanie 20 | trzymanie 40 | niespodzianka ≥ 5% | niespodzianka ≥ 20% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cały okres | 1562 / $14,239.72 / +5.13% / 0.62 | 1562 / $16,139.02 / +5.50% / 0.71 | 1562 / $12,346.62 / +4.73% / 0.54 | 2317 / $11,586.44 / +4.55% / 0.59 | 993 / $16,754.04 / +5.61% / 0.63 | 583 / $14,565.19 / +5.20% / 0.47 | 1849 / $15,247.91 / +5.33% / 0.63 | 1133 / $10,423.91 / +4.27% / 0.54 |
| część 1 | 429 / $6,240.72 / +9.45% / 0.77 | 429 / $6,770.41 / +10.01% / 0.83 | 429 / $5,706.09 / +8.85% / 0.70 | 594 / $7,173.33 / +10.42% / 1.06 | 290 / $7,229.77 / +10.48% / 0.73 | 186 / $5,026.48 / +8.06% / 0.41 | 548 / $7,598.70 / +10.85% / 0.84 | 281 / $4,805.21 / +7.79% / 0.75 |
| część 2 | 551 / $4,636.35 / +7.59% / 0.66 | 551 / $5,319.51 / +8.41% / 0.76 | 551 / $3,962.12 / +6.72% / 0.57 | 823 / $3,080.97 / +5.50% / 0.50 | 350 / $4,983.57 / +8.01% / 0.61 | 197 / $5,733.49 / +8.89% / 0.60 | 640 / $3,821.62 / +6.53% / 0.53 | 411 / $2,700.76 / +4.93% / 0.43 |
| część 3 | 582 / $3,362.64 / +5.89% / 0.44 | 582 / $4,049.10 / +6.82% / 0.53 | 582 / $2,678.41 / +4.89% / 0.35 | 900 / $1,332.14 / +2.66% / 0.19 | 353 / $4,540.70 / +7.45% / 0.55 | 200 / $3,805.22 / +6.50% / 0.44 | 661 / $3,827.59 / +6.53% / 0.49 | 441 / $2,917.94 / +5.25% / 0.43 |
| ostatnie 10 lat | 646 / $4,263.50 / +6.36% / 0.52 | 646 / $5,027.55 / +7.20% / 0.61 | 646 / $3,502.87 / +5.45% / 0.43 | 996 / $1,808.64 / +3.13% / 0.25 | 395 / $5,279.69 / +7.47% / 0.59 | 223 / $4,858.50 / +7.02% / 0.52 | 732 / $4,608.33 / +6.75% / 0.55 | 482 / $2,686.93 / +4.39% / 0.37 |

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
