# PEAD tylko S&P 500: wejście na zamknięciu R czy na otwarciu R+1 (2026-12-18)

Te same dane (pamięć podręczna `repo/cache/gap-2026-12-12`, bez internetu), te same parametry. Jedyna różnica:
wejście na zamknięciu dnia reakcji R albo po cenie otwarcia sesji R+1. Wyjście w obu wariantach na zamknięciu R+10.
Raporty: `backtest-pead-2026-12-18-sp500-close.md` i `backtest-pead-2026-12-18-sp500-next-open.md`.

Kryteria GO ustalone z góry: Sharpe z ostatnich 10 lat co najmniej taki jak SPY (0,80) i wynik po kosztach
dodatni w każdej z 3 części okresu.

| | sp500 + close | sp500 + next_open |
| --- | --- | --- |
| transakcje (cały okres) | 1983 | 1983 |
| % zyskownych | 56,3% | 56,0% |
| średnio na transakcję | +0,71% | +0,67% |
| wynik $ (cały okres) | +$17,101.67 | +$16,131.29 |
| rocznie | +5,67% | +5,50% |
| maks. obsunięcie | -20,44% | -20,71% |
| część 1 (2000-2008), wynik $ | +$8,521.46 | +$8,212.41 |
| część 2 (2008-2017), wynik $ | +$5,353.00 | +$4,658.56 |
| część 3 (2017-2026), wynik $ | +$3,227.20 | +$3,260.32 |
| ostatnie 10 lat: Sharpe | 0,36 | 0,35 |
| ostatnie 10 lat: SPY Sharpe | 0,80 | 0,80 |
| ostatnie 10 lat: rocznie (SPY +13,81%) | +5,40% | +5,30% |
| 3 części na plusie | tak | tak |
| Sharpe 10 lat ≥ SPY 0,80 | nie | nie |
| **werdykt** | **NO-GO** | **NO-GO** |

Wniosek: przesunięcie wejścia na otwarcie następnej sesji prawie nic nie zmienia (trochę mniej zysku). Oba warianty
spełniają warunek trzech części na plusie, ale Sharpe w ostatnich 10 latach (0,35-0,36) jest ponad dwa razy niższy
niż SPY (0,80). Ten sam werdykt dają też pełne warunki skryptu (co najmniej 300 transakcji, obrót miesięczny do
108 000 $: oba spełnione).

Liczba transakcji jest ta sama, bo wejście i wyjście przesuwają się o tę samą jedną sesję, więc te same sygnały trafiają
na wolne miejsca. Uwaga: Sharpe 0,96 dużych spółek z raportu 2026-12-12 był liczony we wspólnym portfelu ze
średnimi spółkami (inne transakcje na 4 miejscach). Sam S&P 500 w osobnym portfelu ma tylko 0,36.

Gotowe dla koordynatora
