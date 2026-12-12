# Backtest noc (SPY) 2026-12-12

Pytanie: czy trzymanie SPY tylko przez noc (kupno na zamknięciu, sprzedaż na otwarciu następnej sesji) daje przewagę? Dzienne notowania SPY z Yahoo, 1993-01-29 do 2026-12-11 (8526 sesji, 8525 nocy). Tylko papier, bot i limity bez zmian.

## Werdykt: NO-GO

- Wynik po kosztach 0,02% nie jest dodatni w: 2006-2015, 2016-dziś.
- Sharpe w ostatnich 10 latach 0.09 nie jest lepszy niż SPY kup i trzymaj 0.80.

Bez kosztów noc daje +10.05% rocznie, z kosztem 0,02% w każdą stronę -0.49% rocznie. Koszt 0,04% na noc (kupno i sprzedaż) przy ok. 252 nocach w roku to ok. 9.6% rocznie.

Warunki GO: wynik po kosztach 0,02% dodatni w każdym z okresów 1993-2005, 2006-2015, 2016-dziś oraz Sharpe w ostatnich 10 latach lepszy niż SPY kup i trzymaj.

## Wyniki (koszt 0,02% przy kupnie i sprzedaży)

### cały okres (1993-02-01 do 2026-12-11)

| | wynik $ (z $5,000.00) | wynik całkowity | rocznie | maks. obsunięcie | Sharpe | % zyskownych dni |
| --- | --- | --- | --- | --- | --- | --- |
| noc (zamknięcie -> otwarcie) | -$763.19 | -15.26% | -0.49% | -72.06% | 0.01 | 52.0% |
| sesja (otwarcie -> zamknięcie) | -$4,811.28 | -96.23% | -9.22% | -96.34% | -0.56 | 50.4% |
| SPY kup i trzymaj z dywidendami | $141,714.92 | +2834.30% | +10.49% | -55.20% | 0.63 | 54.0% |

### 1993-2005 (1993-02-01 do 2005-12-30)

| | wynik $ (z $5,000.00) | wynik całkowity | rocznie | maks. obsunięcie | Sharpe | % zyskownych dni |
| --- | --- | --- | --- | --- | --- | --- |
| noc (zamknięcie -> otwarcie) | $2,019.60 | +40.39% | +2.66% | -44.59% | 0.34 | 53.0% |
| sesja (otwarcie -> zamknięcie) | -$4,066.63 | -81.33% | -12.18% | -81.65% | -0.75 | 48.6% |
| SPY kup i trzymaj z dywidendami | $12,730.15 | +254.60% | +10.30% | -47.50% | 0.65 | 52.4% |

### 2006-2015 (2006-01-03 do 2015-12-31)

| | wynik $ (z $5,000.00) | wynik całkowity | rocznie | maks. obsunięcie | Sharpe | % zyskownych dni |
| --- | --- | --- | --- | --- | --- | --- |
| noc (zamknięcie -> otwarcie) | -$1,666.15 | -33.32% | -3.97% | -37.78% | -0.29 | 50.3% |
| sesja (otwarcie -> zamknięcie) | -$2,988.95 | -59.78% | -8.70% | -62.51% | -0.48 | 51.9% |
| SPY kup i trzymaj z dywidendami | $5,050.75 | +101.01% | +7.23% | -55.20% | 0.44 | 54.9% |

### 2016-dziś (2016-01-04 do 2026-12-11)

| | wynik $ (z $5,000.00) | wynik całkowity | rocznie | maks. obsunięcie | Sharpe | % zyskownych dni |
| --- | --- | --- | --- | --- | --- | --- |
| noc (zamknięcie -> otwarcie) | -$473.94 | -9.48% | -0.91% | -31.08% | -0.02 | 52.4% |
| sesja (otwarcie -> zamknięcie) | -$2,486.42 | -49.73% | -6.09% | -54.50% | -0.40 | 51.0% |
| SPY kup i trzymaj z dywidendami | $15,582.76 | +311.66% | +13.80% | -33.70% | 0.82 | 55.1% |

### ostatnie 10 lat (2016-12-12 do 2026-12-11)

| | wynik $ (z $5,000.00) | wynik całkowity | rocznie | maks. obsunięcie | Sharpe | % zyskownych dni |
| --- | --- | --- | --- | --- | --- | --- |
| noc (zamknięcie -> otwarcie) | $207.86 | +4.16% | +0.41% | -30.14% | 0.09 | 53.0% |
| sesja (otwarcie -> zamknięcie) | -$2,657.76 | -53.16% | -7.30% | -54.50% | -0.48 | 50.9% |
| SPY kup i trzymaj z dywidendami | $13,242.58 | +264.85% | +13.81% | -33.70% | 0.80 | 55.1% |

### ostatnie 3 lata (2023-12-12 do 2026-12-11)

| | wynik $ (z $5,000.00) | wynik całkowity | rocznie | maks. obsunięcie | Sharpe | % zyskownych dni |
| --- | --- | --- | --- | --- | --- | --- |
| noc (zamknięcie -> otwarcie) | $639.67 | +12.79% | +4.09% | -17.77% | 0.45 | 54.7% |
| sesja (otwarcie -> zamknięcie) | -$1,158.02 | -23.16% | -8.41% | -28.40% | -0.60 | 50.7% |
| SPY kup i trzymaj z dywidendami | $2,914.72 | +58.29% | +16.54% | -18.76% | 1.04 | 55.9% |

## Porównanie nocy z SPY kup i trzymaj (koszt 0,02%)

| okres | noc: rocznie | SPY: rocznie | noc: Sharpe | SPY: Sharpe | noc: obsunięcie | SPY: obsunięcie |
| --- | --- | --- | --- | --- | --- | --- |
| cały okres | -0.49% | +10.49% | 0.01 | 0.63 | -72.06% | -55.20% |
| 1993-2005 | +2.66% | +10.30% | 0.34 | 0.65 | -44.59% | -47.50% |
| 2006-2015 | -3.97% | +7.23% | -0.29 | 0.44 | -37.78% | -55.20% |
| 2016-dziś | -0.91% | +13.80% | -0.02 | 0.82 | -31.08% | -33.70% |
| ostatnie 10 lat | +0.41% | +13.81% | 0.09 | 0.80 | -30.14% | -33.70% |
| ostatnie 3 lata | +4.09% | +16.54% | 0.45 | 1.04 | -17.77% | -18.76% |

## Wrażliwość na koszt (wynik całkowity / rocznie / Sharpe)

| okres | noc 0,00% | noc 0,02% | noc 0,05% | sesja 0,00% | sesja 0,02% | sesja 0,05% |
| --- | --- | --- | --- | --- | --- | --- |
| cały okres | +2464.25% / +10.05% / 0.96 | -15.26% / -0.49% / 0.01 | -99.49% / -14.44% / -1.42 | +14.24% / +0.39% / 0.10 | -96.23% / -9.22% / -0.56 | -99.98% / -21.95% / -1.56 |
| 1993-2005 | +416.35% / +13.55% / 1.50 | +40.39% / +2.66% / 0.34 | -80.10% / -11.75% / -1.39 | -31.34% / -2.87% / -0.11 | -81.33% / -12.18% / -0.75 | -97.35% / -24.51% / -1.71 |
| 2006-2015 | +82.48% / +6.20% / 0.57 | -33.32% / -3.97% / -0.29 | -85.27% / -17.43% / -1.58 | +10.08% / +0.96% / 0.14 | -59.78% / -8.70% / -0.48 | -91.12% / -21.50% / -1.41 |
| 2016-dziś | +172.15% / +9.58% / 0.86 | -9.48% / -0.91% / -0.02 | -82.64% / -14.78% / -1.34 | +51.15% / +3.85% / 0.35 | -49.73% / -6.09% / -0.40 | -90.36% / -19.24% / -1.53 |
| ostatnie 10 lat | +184.71% / +11.03% / 0.95 | +4.16% / +0.41% / 0.09 | -76.95% / -13.64% / -1.20 | +28.05% / +2.50% / 0.25 | -53.16% / -7.30% / -0.48 | -89.63% / -20.27% / -1.59 |
| ostatnie 3 lata | +52.44% / +15.08% / 1.43 | +12.79% / +4.09% / 0.45 | -28.21% / -10.46% / -1.04 | +3.85% / +1.27% / 0.16 | -23.16% / -8.41% / -0.60 | -51.09% / -21.21% / -1.74 |

Koszt podany w każdą stronę (kupno i sprzedaż), czyli noc lub sesja płaci go dwa razy.

## Dane

- Yahoo: dzienne otwarcie i zamknięcie SPY (bez korekty o dywidendy) oraz dywidendy z datą odcięcia.
- Dywidendy: 136 wypłat w okresie, razem $113.38 na akcję. Każda trafia do nocy kończącej się otwarciem w dniu odcięcia, a do SPY kup i trzymaj w tym samym dniu; sesja dywidend nie dostaje.
- Podejrzane otwarcia: równe poprzedniemu zamknięciu 159 dni, równe zamknięciu tego dnia 85 dni (z tego 141 przed 2000 r.), razem 2.8% sesji. Zostają w wyniku.

## Założenia i ograniczenia

- Cały rachunek w każdej transakcji ($5,000.00 na start), ułamki akcji, zysk reinwestowany (procent składany).
- Wynik roczny to średnioroczny wzrost (CAGR) od zamknięcia przed pierwszym dniem okresu do jego ostatniego dnia.
- Noc należy do okresu według dnia sprzedaży (otwarcia). Ostatnie 10 i 3 lata liczone wstecz od 2026-12-11.
- Sharpe: dzienne zwroty, razy pierwiastek z 252, stopa wolna od ryzyka 0. Maks. obsunięcie na wartości rachunku po każdej transakcji (dla nocy: po otwarciu, więc spadki w trakcie sesji nie są widoczne).
- Kupno dokładnie na zamknięciu i sprzedaż dokładnie na otwarciu (aukcje) to założenie; koszt 0,02% to przybliżenie spreadu i poślizgu. Bez prowizji, bez odsetek od gotówki w ciągu dnia, bez podatków.
- Noc trzyma SPY ok. 17,5 godziny na dobę (i weekendy), ale bez handlu w sesji; SPY kup i trzymaj cały czas.

Gotowe dla koordynatora
