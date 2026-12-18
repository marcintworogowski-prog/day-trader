# PEAD S&P 500, wejście na otwarciu R+1: bez potwierdzenia i z potwierdzeniem (2026-12-18)

Te same dane (pamięć podręczna `repo/cache/gap-2026-12-12`, bez internetu), te same parametry. Każdy wariant to osobny
portfel (5000 $, najwyżej 4 pozycje po 1250 $). Jedyna różnica: z `--confirm` sygnał przechodzi tylko wtedy, gdy
w dniu reakcji R zamknięcie jest co najmniej 2% powyżej zamknięcia poprzedniej sesji, a obrót (cena x wolumen) w dniu R
jest co najmniej 1,5 raza większy niż średnia z 50 sesji przed R.
Raporty: `backtest-pead-2026-12-18-sp500-next-open.md` i `backtest-pead-2026-12-18-sp500-next-open-confirm.md`.

Kryteria GO ustalone z góry: co najmniej 300 transakcji, wynik po kosztach dodatni w każdej z 3 części okresu,
Sharpe z ostatnich 10 lat co najmniej taki jak SPY (0,80), obrót miesięczny do 108 000 $.

## Cały okres (2000-01-04 do 2026-12-11)

| | sp500 + next_open | sp500 + next_open + confirm |
| --- | --- | --- |
| transakcje | 1983 | 1562 |
| średnio na transakcję | +0,67% | +0,77% |
| rocznie | +5,50% | +5,13% |
| Sharpe | 0,60 | 0,62 |
| maks. obsunięcie | -20,71% | -17,86% |
| wynik $ | +$16,131.29 | +$14,239.72 |
| maks. obrót w miesiącu | $23,100.94 | $21,678.73 |

## Części okresu i ostatnie 10 lat

Każda komórka: transakcje / średnio na transakcję / rocznie / Sharpe / maks. obsunięcie / wynik $.

| okres | sp500 + next_open | sp500 + next_open + confirm | SPY: rocznie / Sharpe |
| --- | --- | --- | --- |
| część 1 (2000-2008) | 596 / +1,15% / +11,44% / 0,81 / -20,71% / +$8,212.41 | 429 / +1,22% / +9,45% / 0,77 / -17,86% / +$6,240.72 | -4,00% / -0,08 |
| część 2 (2008-2017) | 673 / +0,54% / +7,61% / 0,58 / -19,74% / +$4,658.56 | 551 / +0,67% / +7,59% / 0,66 / -19,09% / +$4,636.35 | +15,60% / 0,96 |
| część 3 (2017-2026) | 714 / +0,39% / +5,74% / 0,37 / -28,47% / +$3,260.32 | 582 / +0,53% / +5,89% / 0,44 / -27,40% / +$3,362.64 | +13,20% / 0,75 |
| ostatnie 10 lat | 791 / +0,38% / +5,30% / 0,35 / -27,95% / +$3,378.44 | 646 / +0,59% / +6,36% / 0,52 / -23,55% / +$4,263.50 | +13,81% / 0,80 |

## Kryteria GO

| kryterium | sp500 + next_open | sp500 + next_open + confirm |
| --- | --- | --- |
| co najmniej 300 transakcji | tak (1983) | tak (1562) |
| 3 części na plusie po kosztach | tak | tak |
| Sharpe 10 lat ≥ SPY 0,80 | nie (0,35) | nie (0,52) |
| obrót miesięczny do 108 000 $ | tak | tak |
| **werdykt** | **NO-GO** | **NO-GO** |

Wniosek: potwierdzenie poprawia średni wynik na transakcję, Sharpe i obsunięcie w ostatnich 10 latach (Sharpe z 0,35
na 0,52), ale to wciąż wyraźnie mniej niż SPY (0,80). Cały okres: mniej transakcji i trochę mniejszy wynik roczny.
Tabela wybranych spółek (TSLA, NVDA, AAPL, MSFT, AMZN, META, GOOGL) jest w raporcie z potwierdzeniem, tylko
informacyjnie: razem 11 transakcji, za mało, żeby coś z nich wnioskować.

Gotowe dla koordynatora
