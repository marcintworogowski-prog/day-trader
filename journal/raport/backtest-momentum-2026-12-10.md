# Backtest momentum 2026-12-10

Pytanie: czy dobry początek sesji (do 10:30 ET) zapowiada wzrost w ostatnich 30 minutach (15:30-16:00 ET)? SPY i QQQ, słupki 1h z Yahoo, 2024-01-17 do 2026-12-09 (728 sesji). Tylko papier, bot i limity bez zmian.

## Werdykt: NO-GO

- Wynik po kosztach nie jest dodatni w: rok 1, rok 2, rok 3.
- Sharpe -5.28 nie jest lepszy niż SPY 0.99.

Przed kosztami średnia transakcja daje -0.0044%, a koszt to 0.10% (poślizg przy kupnie i sprzedaży). Przewagi nie ma nawet przed kosztami.

## Wynik reguły (tylko long, po kosztach)

| | transakcje | % zyskownych | wynik $ | wynik % | średnio na transakcję | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SPY | 400 | 24.2% | -$535.12 | -10.70% | -$1.34 | $548.46 (10.97%) | -5.83 |
| QQQ | 385 | 26.2% | -$488.46 | -9.77% | -$1.27 | $507.02 (10.14%) | -4.56 |
| **razem** | 785 | 25.2% | -$1023.58 | -20.47% | -$1.30 | $1055.48 (21.11%) | -5.28 |

Wynik % i obsunięcie liczone od budżetu $5000.00. Pozycja $1250.00 na transakcję, najwyżej 2 naraz.

## Porównanie z SPY kup i trzymaj

| | wynik $ | wynik % | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- |
| reguła (razem) | -$1023.58 | -20.47% | $1055.48 (21.11%) | -5.28 |
| SPY za cały budżet | $2630.07 | +52.60% | $1225.97 (19.00%) | 0.99 |

SPY: od zamknięcia 2024-01-16 do zamknięcia 2026-12-09, bez dywidend. Z dywidendami (bez reinwestycji) byłoby ok. +56.80%.

## Wyniki osobno dla każdego roku

| | transakcje | % zyskownych | wynik $ | wynik % | średnio na transakcję | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| rok 1 (2024-01-17 do 2025-01-16) | 287 | 23.7% | -$423.30 | -8.47% | -$1.47 | $423.30 (8.47%) | -6.38 |
| - w tym SPY | 147 | 22.4% | -$210.24 | -4.20% | -$1.43 | $210.24 (4.20%) | -6.62 |
| - w tym QQQ | 140 | 25.0% | -$213.06 | -4.26% | -$1.52 | $213.38 (4.27%) | -5.87 |
| rok 2 (2025-01-17 do 2026-01-16) | 261 | 27.2% | -$311.87 | -6.24% | -$1.19 | $311.87 (6.24%) | -4.58 |
| - w tym SPY | 132 | 26.5% | -$162.11 | -3.24% | -$1.23 | $162.11 (3.24%) | -5.01 |
| - w tym QQQ | 129 | 27.9% | -$149.77 | -3.00% | -$1.16 | $150.62 (3.01%) | -3.97 |
| rok 3 (2026-01-20 do 2026-12-09, niepełny) | 237 | 24.9% | -$288.40 | -5.77% | -$1.22 | $320.31 (6.41%) | -4.97 |
| - w tym SPY | 121 | 24.0% | -$162.77 | -3.26% | -$1.35 | $176.12 (3.52%) | -5.90 |
| - w tym QQQ | 116 | 25.9% | -$125.63 | -2.51% | -$1.08 | $144.19 (2.88%) | -3.86 |

| | SPY kup i trzymaj | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- |
| rok 1 | +24.57% | 8.41% | 1.78 |
| rok 2 | +16.91% | 19.00% | 0.91 |
| rok 3 | +4.78% | 11.46% | 0.41 |

Yahoo dał 729 sesji (730 to sesje, nie dni kalendarzowe), czyli 3 lata liczone od pierwszej sesji zamiast dwóch. GO wymaga dodatniego wyniku w każdym z nich. Licząc tylko rok 1 i rok 2, werdykt byłby taki sam.

## Wariant odwrotny (sygnał ujemny, tylko informacyjnie)

| | transakcje | % zyskownych | wynik $ | wynik % | średnio na transakcję | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| kupno, gdy sygnał ujemny | 657 | 31.5% | -$712.78 | -14.26% | -$1.08 | $726.68 (14.52%) | -3.35 |
| krótka sprzedaż, gdy sygnał ujemny | 657 | 25.7% | -$929.94 | -18.60% | -$1.42 | $929.94 (18.60%) | -4.31 |

Nie wpływa na werdykt.

## Wrażliwość wyniku (razem)

| | transakcje | % zyskownych | wynik $ | wynik % | średnio na transakcję | maks. obsunięcie | Sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| reguła | 785 | 25.2% | -$1023.58 | -20.47% | -$1.30 | $1055.48 (21.11%) | -5.28 |
| bez poślizgu | 785 | 48.5% | -$42.86 | -0.86% | -$0.05 | $101.06 (2.01%) | -0.23 |
| oficjalne dzienne zamknięcie (aukcja) zamiast słupka 1h | 780 | 25.6% | -$972.32 | -19.45% | -$1.25 | $1004.20 (20.08%) | -4.94 |
| tylko całe akcje (jak w bocie) | 785 | 25.2% | -$756.36 | -15.13% | -$0.96 | $773.57 (15.47%) | -5.20 |

## Jak Yahoo dzieli sesję na słupki 1h

SPY:

| początki słupków (ET) | ile sesji |
| --- | --- |
| 09:30, 10:30, 11:30, 12:30, 13:30, 14:30, 15:30 | 721 |
| 09:30, 10:30, 11:30, 13:00 | 7 |
| 09:30, 10:30, 11:30, 13:30, 14:30, 15:30 | 1 |

QQQ:

| początki słupków (ET) | ile sesji |
| --- | --- |
| 09:30, 10:30, 11:30, 12:30, 13:30, 14:30, 15:30 | 721 |
| 09:30, 10:30, 11:30, 13:00 | 7 |
| 09:30, 10:30, 11:30, 13:30, 14:30, 15:30 | 1 |

- Ostatni słupek pełnej sesji zaczyna się o 15:30 i ma tylko 30 minut (15:30-16:00 ET): **tak, w każdej**.
- Dlatego kupno jest na zamknięciu słupka 14:30 (kończy się o 15:30), a sprzedaż na zamknięciu słupka 15:30.
- SPY: zamknięcie słupka 15:30 a oficjalne dzienne zamknięcie: różnica typowo 0.008%, najwięcej 1.05% (2025-04-09).
- QQQ: zamknięcie słupka 15:30 a oficjalne dzienne zamknięcie: różnica typowo 0.007%, najwięcej 0.26% (2026-11-20).
- Pominięte dni skrócone (koniec o 13:00): 2024-07-03, 2024-11-29, 2024-12-24, 2025-07-03, 2025-11-28, 2025-12-24, 2026-11-27.
- Pominięte dni z brakującym słupkiem: brak.
- Sesje, których nie ma w danych 1h: brak.

## Założenia i ograniczenia

- Ułamki akcji dozwolone, stała pozycja (bez reinwestowania), bez prowizji i bez odsetek od gotówki.
- Sharpe: dzienne zwroty od całego budżetu (dzień bez transakcji to 0), razy pierwiastek z 252, stopa wolna od ryzyka 0.
- Reguła trzyma akcje 30 minut dziennie, a SPY kup i trzymaj cały czas, więc ryzyka nie da się porównać wprost.
- Ceny bez korekty o dywidendy: w dniu odcięcia (4 razy w roku) sygnał jest lekko zaniżony.
- Kupno i sprzedaż dokładnie na zamknięciu słupka to założenie; prawdziwe ceny mogą być gorsze.

Gotowe dla koordynatora
