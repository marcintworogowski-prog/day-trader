# Status

Najnowszy wpis na górze. Każdy wpis maks. 10 linii.

## 2027-01-01 21:51 ET: raport tygodnia (automat)

- Plik `journal/raport/2027-01-01.md`, Issue "Raport tygodnia 2027-01-01".
- Tydzień: 0 transakcji, $0.00 (+0.00%), SPY -2.27%. Od startu: 51 transakcji, -$183.97 (-3.68%).
- Dni sesji bez problemów technicznych: 0 z 4.
- Do decyzji: Pętla nie działała przed 9:30 w 4 z 4 dni sesji (2026-12-28: pierwszy krok brak, 2026-12-29: pierwszy krok brak, 2026-12-30: pierwszy krok brak, 2026-12-31: pierwszy krok brak).

Gotowe dla koordynatora

## 2026-12-29 16:46 (czas PL): news-bot: zapis wszystkich dopasowanych nagłówków

- Nowe: `journal/news-bot/naglowki/RRRR-MM-DD.csv` (czas ET, spółka, reguła, kierunek, nagłówek, źródło, decyzja). Bez powtórek, nowy wiersz tylko przy zmianie decyzji. W raporcie dnia jedna linia z liczbą nagłówków i spółek pominiętych przez wiadomości w obie strony.
- Decyzje handlowe, `news_map.json`, `limits.json`, `state.json` i workflow bez zmian. Błąd zapisu trafia tylko do logu; zapis idzie w zwykłym commicie kroku.
- Testy: 726 z 727 OK (8 nowych); 1 znany błąd poza news-botem: `test_entry` HTTP 429 zależy od daty.
- Próba lokalna, sesja 2026-12-28 na prawdziwych danych, z zapisem i bez: dziennik, stan i log identyczne (7 wejść). Zapis: 67 nagłówków, 2545 wierszy, ok. 0,4 MB.
- Decyzja jest dla spółki, nie dla pojedynczego nagłówka: przy wejściu "wejście" mają wszystkie nagłówki tej spółki z okna 6 h.
- Niepewne: pracująca pętla ma stary kod; plik pojawi się dopiero po następnym starcie bota z kolejki. Przy komplecie pozycji i poza oknem wejść wszystkie nagłówki dostają nowy wiersz, stąd dużo wierszy.

Gotowe dla koordynatora

## 2026-12-29 15:48 (czas PL): news-bot: budzik w chmurze, bez komputera właściciela

- Nowe: `news-bot-starter.yml` + `bot/news_bot/starter.py`, środowisko GitHub `news-bot-zegar` (60 min, bez sekretów). Co ok. godzinę sprawdza kalendarz NYSE i w razie potrzeby uruchamia news-bota dwa razy, potem uruchamia sam siebie; zapasowy cron `23 * * * *`. W `news-bot.yml` doszła tylko nazwa uruchomienia ("(próba)").
- Strategia, `news_map.json`, `limits.json` bez zmian, state.json zmienia tylko bot. Zadania Windows ani `scripts/` nie było, nic nie usuwałem.
- Dziś: bot uruchomiony o 14:36 UTC (nr 17), drugi start czeka w kolejce (nr 18). Commity bota z krokami 09:36 (`982362b`) i 09:45 ET (`1bc098e`).
- Testy: 718 z 719 OK (15 nowych); 1 znany błąd poza news-botem: `test_entry` HTTP 429 zależy od daty.
- Próba na GitHubie (zegar 1 min): 3 samodzielne przejścia z rzędu, dorzucony drugi start wchłonięty ("cancelled"), jeden łańcuch, 0 deploymentów. Przywrócone 60 min, budzik nr 6 czeka.
- Wyłączenie budzika: `gh workflow disable news-bot-starter.yml`, potem `gh run cancel <id czekającego>`. Włączenie: `gh workflow enable news-bot-starter.yml` i `gh workflow run news-bot-starter.yml`.
- Niepewne: budzik nie uruchomił jeszcze sam news-bota na GitHubie (bot już pracował); pierwszy raz powinien to zrobić w śr 2026-12-30 między 13:15 a 14:30 UTC, jeśli nie wyprzedzi go cron.

Gotowe dla koordynatora

## 2026-12-26 09:29 (czas PL): news-bot: ponowna kontrola pętli co 15 min, bez zmian w kodzie

- To samo polecenie przyszło drugi raz; zmiana jest w repo od 2026-12-25 (`dfecac9`). Sprawdzone punkt po punkcie: zgodna z poleceniem, nic nie trzeba było poprawiać.
- Strategia, `news_map.json`, `limits.json` i pozycja QCOM bez zmian.
- Testy: 703 z 704 OK; 1 znany błąd poza news-botem: `test_entry` HTTP 429 zależy od daty.
- Actions: run 51921893611 (dry_run=true): sukces, sobota = NYSE zamknięta, 0 kroków. Pełna próba pętli to nadal run 51859996588 z 25.12 (4 kroki, 0 błędów).
- Niepewne: prawdziwa pętla z pushem ruszy pierwszy raz w pon 2026-12-28. Starty z harmonogramu 21-25.12 przychodziły najwcześniej o 19:13 UTC; przy takim spóźnieniu pętla obejmie tylko ostatnie ok. 2 h sesji.
- Do decyzji: workflow `paper-bot` (bot ORB) jest na GitHubie wyłączony ręcznie. Czy tak ma być?

Gotowe dla koordynatora

## 2026-12-25 21:34 ET: raport tygodnia (automat)

- Plik `journal/raport/2026-12-25.md`, Issue "Raport tygodnia 2026-12-25".
- Tydzień: 0 transakcji, $0.00 (+0.00%), SPY +1.77%. Od startu: 51 transakcji, -$183.97 (-3.68%).
- Dni sesji bez problemów technicznych: 0 z 4.
- Do decyzji: Pętla nie działała przed 9:30 w 4 z 4 dni sesji (2026-12-21: pierwszy krok brak, 2026-12-22: pierwszy krok brak, 2026-12-23: pierwszy krok brak, 2026-12-24: pierwszy krok brak).
- Do decyzji: Tydzień +0.00% wobec SPY +1.77%.

Gotowe dla koordynatora

## 2026-12-25 23:52 (czas PL): news-bot: pętla co 15 min w jednym zadaniu, zapasowe starty, licznik kroków

- `news-bot.yml` + `news_bot.py --loop`: czeka na otwarcie (do 90 min), krok co 15 min z commitem i pushem, po zamknięciu krok końcowy z raportem (raz), koniec najpóźniej po 340 min (limit zadania 350). Cron `7,37 13-20 * * 1-5` UTC, zapasowy start czeka w kolejce `news-bot`; brak kroku, gdy ostatni był mniej niż 10 min temu.
- Raport dnia: "kroki dziś: X z Y oczekiwanych" (Y = 27, w krótszej sesji 15). Próby mają osobną grupę `news-bot-dry`, żeby nie wypchnęły z kolejki zapasowego startu.
- Strategia, `news_map.json`, `limits.json` i pozycja QCOM w state.json bez zmian.
- Testy: 703 z 704 OK (69 w `test_news_bot.py`, 18 nowych); 1 znany błąd poza zmianą: `test_entry` HTTP 429 zależy od daty.
- Actions: run 51859991594 (dry_run=true): sukces, NYSE zamknięta (święto), 0 kroków. Run 51859996588 (dry_run, now 2026-12-24 12:15): 4 kroki, raport końcowy, 0 błędów.
- Niepewne: w dniach 21-25.12 pierwszy start w sesji przychodził dopiero 19:13-19:50 UTC. Jeśli nowy cron też się tak spóźni, pętla obejmie tylko koniec sesji; pokaże to licznik w pon 2026-12-28. Prawdziwa pętla z pushem nie działała jeszcze na Actions.
- QCOM: w próbie stop (162.66) był już trafiony, więc w poniedziałek pierwszy krok zapewne zamknie pozycję (ok. -0,20 $).

Gotowe dla koordynatora

## 2026-12-19 17:03 (czas PL): news-bot: krótkie starty co 15 min, kontrola sesji NYSE, state.json

- `news-bot.yml`: cron `*/15 13-21 * * 1-5` UTC + `workflow_dispatch` (dry_run domyślnie true, opcjonalnie `now`); concurrency `news-bot` bez nakładania; 1 krok na start (`--scheduled --commit`), limit 12 min.
- Kod: faza sesji z America/New_York i kalendarza NYSE (święta, krótsze sesje); poza sesją nic nie robi; do 45 min po zamknięciu jeden krok końcowy z raportem dziennym (raz). Otwarte pozycje w `journal/news-bot/state.json` (commit bota); odrzucony push: jeden pull --rebase, bez force. Usunięta pętla `--loop`.
- Actions: run 50508251824 (dry_run=true): TA-Lib 0.8.4 zainstalowany (61 funkcji CDL), sobota = closed, sukces. Run 50508359488 (dry_run, now 2026-12-18 11:00): pełny krok, wejście GD jak lokalnie, bez błędów danych, sukces.
- Wcześniejszy run 50507301277 (push, stara wersja pliku z c2dd63e): błąd pliku workflow, 0 zadań; nowa wersja go nie powtarza.
- Testy: 685 z 686 OK (51 w `test_news_bot.py`, nowe: godziny sesji lato/zima, święta, krótsza sesja, strefa, stan, push, krok końcowy); 1 błąd poza zmianą: `test_entry` HTTP 429 zależy od daty.
- Uwaga: harmonogram jest WŁĄCZONY od tego pushu, pierwszy prawdziwy krok papierowy w pon 2026-12-21. Repo publiczne, minuty Actions bez opłat. GitHub może spóźniać starty.

Gotowe dla koordynatora

## 2026-12-19 16:50 (czas PL): nowy news-bot papierowy (bot/news_bot/), tylko ręczny start

- Nowe: `bot/news_bot/` (news_bot.py, domino.py, candles.py, feeds.py, limits.json, requirements.txt), `bot/news_map.json` (25 reguł: geopolityka, Fed, inflacja, surowce, cła, wyniki, analitycy; 69 spółek z S&P 500), `.github/workflows/news-bot.yml` (tylko workflow_dispatch), `journal/news-bot/trades.csv`. Bot ORB, raport tygodnia i backtesty bez zmian.
- Wejście tylko przy zgodności: wiadomość + trend 1d (SMA50) + formacja 1h (TA-Lib, 61 funkcji CDL) + świeca 15m; kupno lub krótka, stop za świecą 15m, cel 2R, maks. 5 sesji; 250 $, 4 x 62,50 $, ułamki, koszt 0,05%/stronę w cenie.
- TA-Lib 0.8.4: gotowa paczka na Windows (zainstalowana) i Linux (manylinux, sprawdzona przez pip download); na GitHub Actions nieuruchomione.
- Powtórka pt 2026-12-18 (bez zapisu): 4 wejścia: GD kupno 10:45, NOC kupno 11:30 (obie otwarte), NKE krótka 13:00 (cel, +1,08 $), NEM krótka 14:15 (stop, -0,20 $).
- Testy: 671 z 672 OK (37 nowych w `repo/tests/test_news_bot.py`); 1 błąd poza zmianą: `test_entry` HTTP 429 zależy od daty. Testy w `repo/` nie trafiają na GitHuba.
- Niepewne: dużo spółek pomijanych przez wiadomości w obie strony (np. energia); słowa kluczowe dają fałszywe trafienia; Yahoo RSS spółki trzyma ok. 20 ostatnich wiadomości, więc powtórka starszego dnia widzi mniej; Google raz odpowiedział HTTP 429 (dodana 1 ponowna próba).
- Do decyzji: harmonogram (sesja 6,5 h > limit zadania 6 h, potrzebne 2 starty); czy "poślizg w cenie" to ten sam koszt 0,05% (tak przyjąłem).

Gotowe dla koordynatora

## 2026-12-18 18:02 ET: raport tygodnia (automat)

- Plik `journal/raport/2026-12-18.md`, Issue "Raport tygodnia 2026-12-18".
- Tydzień: 0 transakcji, $0.00 (+0.00%), SPY +3.13%. Od startu: 51 transakcji, -$183.97 (-3.68%).
- Dni sesji bez problemów technicznych: 0 z 5.
- Do decyzji: Pętla nie działała przed 9:30 w 5 z 5 dni sesji (2026-12-14: pierwszy krok brak, 2026-12-15: pierwszy krok brak, 2026-12-16: pierwszy krok brak, 2026-12-17: pierwszy krok brak, 2026-12-18: pierwszy krok brak).
- Do decyzji: Tydzień +0.00% wobec SPY +3.13%.

Gotowe dla koordynatora

## 2026-12-18 15:50 (czas PL): backtest RSI(2) na rynku EU (DAX 40 + AEX 25, EUR): NO-GO

- `bot/backtest_reversion.py`: nowa flaga `--market us|eu` (domyślnie us; raport US bez flagi i z `--market us` identyczny bajt w bajt). Bot i limity bez zmian.
- EU: listy DAX 40 i AEX 25 z Wikipedii (Airbus AIR.PA -> AIR.DE), Yahoo .DE/.AS, osobny cache `repo/cache/eu-2026-12-18` (CON.DE zapisany jako `_CON.DE`). Pobieranie ok. 3 min, 65 z 65 spółek, Stooq nieużyty (blokuje skrypty sprawdzaniem przeglądarki).
- Raport `journal/raport/backtest-reversion-eu-2026-12-18.md`: 4302 transakcje, -0,86% rocznie, obsunięcie -53,83%; części: -1503,82 / +1266,42 / -777,20 EUR.
- NO-GO: części 1 i 3 na minusie, Sharpe 10 lat -0,07 (DAX 0,52, próg 1,0), 10 lat rocznie -0,98%, po stresie -3,98%. Obrót maks. 62 628 EUR (warunek spełniony).
- Wrażliwość: tylko bez kosztów wynik dodatni (10 lat Sharpe 0,60), nadal poniżej DAX i 1,0. Koszt 0,10% na stronę zjada przewagę.
- Testy: 634 z 635 OK (16 nowych: mapowanie symboli, nazwy Windows, flaga, werdykt EU, Stooq, cały raport EU). Nadal 1 błąd poza zmianą: `test_entry` HTTP 429 zależy od daty.
- Niepewne: wynik bez kursu walut i podatku od zysków; błąd przeżywalności (dzisiejsze listy).

Gotowe dla koordynatora

## 2026-12-18 15:22 (czas PL): backtest powrót do średniej RSI(2) (S&P 500, 2000-2026): NO-GO

- Nowe: `bot/backtest_reversion.py` (`--save`, `--offline`, `--day`; dane i statystyki z `backtest_pead.py` / `backtest_gap.py`), raport `journal/raport/backtest-reversion-2026-12-18.md` (offline z `repo/cache/gap-2026-12-12`). Bot i limity bez zmian.
- Reguła ustalona z góry: zamknięcie > średnia 200 dni i RSI(2) < 10, wejście na otwarciu t+1, wyjście gdy zamknięcie > średnia 5 dni, najpóźniej po 5 sesjach; 4 x 1250 $, koszt 0,05%.
- 7318 transakcji, 63,7% zyskownych, +0,18% na transakcję, +5,60% rocznie, obsunięcie -23,31%. Części: +$6,451.50 / +$4,679.88 / +$4,678.88. Obrót maks. $78,205.67.
- NO-GO: Sharpe ostatnich 10 lat 0,54 wobec SPY 0,80 (pozostałe 3 warunki spełnione). Wynik zawyżony przez błąd przeżywalności.
- Wrażliwość: koszty x2 zjadają większość zysku (10 lat Sharpe 0,20); nawet bez kosztów 0,89.
- Testy: 618 z 619 OK (22 nowe w `repo/tests/test_backtest_reversion.py`: RSI(2), średnie, wyjście, lokalnie). Nadal 1 błąd poza zmianą: `test_entry` HTTP 429 zależy od daty.

Gotowe dla koordynatora

## 2026-12-18 15:11 (czas PL): PEAD S&P 500, otwarcie R+1, z potwierdzeniem (`--confirm`): NO-GO

- `bot/backtest_pead.py`: nowa flaga `--confirm` (domyślnie wyłączona): sygnał tylko gdy w dniu R zamknięcie co najmniej +2% wobec poprzedniej sesji i obrót co najmniej 1,5x średniej z 50 sesji przed R. Bez flagi oba wcześniejsze raporty wychodzą identyczne (diff, offline). Bot i limity bez zmian.
- Raport (offline, osobny portfel): `journal/raport/backtest-pead-2026-12-18-sp500-next-open-confirm.md`, z tabelą 7 spółek (tylko informacyjnie). Porównanie: `...-porownanie-confirm.md`.
- Bez potwierdzenia: 1983 transakcje, +0,67% na transakcję, +5,50% rocznie, Sharpe 10 lat 0,35. Z potwierdzeniem: 1562, +0,77%, +5,13%, Sharpe 10 lat 0,52, obsunięcie -17,86%.
- Z potwierdzeniem: 3 części na plusie, ponad 300 transakcji, obrót maks. $21,678.73, ale Sharpe 10 lat 0,52 jest poniżej SPY 0,80, więc NO-GO.
- 7 spółek (TSLA, NVDA, AAPL, MSFT, AMZN, META, GOOGL): razem 11 transakcji, za mało na wnioski.
- Testy: 596 z 597 OK (lokalnie). Nadal 1 błąd poza zmianą: `test_entry` HTTP 429 zależy od daty.
- Niepewne: skrypt wymaga Sharpe „lepszy niż SPY”, a kryterium z polecenia to „co najmniej taki”. Nie zmieniałem, bo bez wpływu na wynik (0,52 wobec 0,80).

Gotowe dla koordynatora

## 2026-12-18 14:59 (czas PL): PEAD tylko S&P 500, wejście na otwarciu R+1: NO-GO

- `bot/backtest_pead.py`: nowe flagi `--universe all|sp500` i `--entry close|next_open` (domyślnie all i close). Bez flag raport identyczny z `backtest-pead-2026-12-12.md` (sprawdzone diffem, offline). Bot, strategia i limity bez zmian.
- next_open: kupno po cenie otwarcia R+1, sprzedaż na zamknięciu R+10 jak dotąd. Miejsce zwolnione na zamknięciu wolne dopiero od następnej sesji.
- Raporty (offline, z pamięci podręcznej): `journal/raport/backtest-pead-2026-12-18-sp500-next-open.md`, `...-sp500-close.md`, tabela `...-porownanie.md`.
- sp500 + close: 1983 transakcje, +$17,101.67, Sharpe 10 lat 0,36. sp500 + next_open: 1983, +$16,131.29, Sharpe 10 lat 0,35. SPY 0,80.
- Oba: 3 części na plusie, ale Sharpe 10 lat poniżej SPY, więc NO-GO według kryteriów ustalonych z góry. Sharpe 0,96 dużych spółek z 12.12 wynikał ze wspólnego portfela ze średnimi.
- Testy: 595 z 596 OK (3 nowe testy PEAD, lokalnie). 1 błąd poza zmianą: `test_entry` HTTP 429 zależy od daty (2026-10-19 jest już ponad 60 dni wstecz). Do poprawki osobno.

Gotowe dla koordynatora

## 2026-12-12 (czas PL): backtest PEAD (dryf po wynikach, S&P 500 + 400, 2000-2026): NO-GO

- Nowe: `bot/backtest_pead.py`, raport `journal/raport/backtest-pead-2026-12-12.md`. Pętla, strategia i limity bez zmian. Dane: 902 z 902 spółek, 0 brakujących; historia wyników ze strony kalendarza Yahoo (naprawa HTTP 406).
- 2184 transakcje, 55,9% zyskownych, +0,82% na transakcję, +$21,644.93 (+6,41% rocznie, obsunięcie -22,14%); SPY +7,91% rocznie (obsunięcie -55,20%).
- Części okresu, wszystkie na plusie: +$9,388.47 / +$6,182.23 / +$6,074.22. Obrót maks. $26,777.74 w miesiącu (0 miesięcy ponad 108 000 $).
- Werdykt NO-GO: Sharpe w ostatnich 10 latach 0,56, SPY 0,80. Średnie spółki ciągną w dół (10 lat: -$5.15, Sharpe 0,00).
- Uwaga: duże spółki mają Sharpe 0,96 w ostatnich 10 latach (lepiej niż SPY 0,80), 61,4% zyskownych, obsunięcie -15,50%. To kandydat do testu na papierze. Ale to wybór po fakcie (grupa wybrana z wyników), z błędem przeżywalności, a wiersz liczony we wspólnym portfelu z średnimi. Przed testem na papierze warto osobny backtest tylko S&P 500.
- Wrażliwość: koszty x2 nadal na plusie; trzymanie 5 sesji i próg 20% wyraźnie gorsze.
- Testy: 593 OK (lokalnie).

Gotowe dla koordynatora

## 2026-12-12 14:02 (czas PL): backtest luka w górę (S&P 1500, 2000-dziś): NO-GO

- Nowe: `bot/backtest_gap.py`, raport `journal/raport/backtest-gap-2026-12-12.md`; w `bot/backtest_inplay.py` tylko nazwy plików pamięci podręcznej. Pętla, strategia i limity bez zmian.
- 2671 transakcji, 43,4% zyskownych, -0,07% na transakcję, -$1,902.57. Okresy: 2000-2009 +$700.99, 2010-2018 +$1,208.91, 2019-dziś -$3,812.47.
- Ostatnie 10 lat: Sharpe 0,10 wobec SPY 0,80. Duże spółki na plusie (+$2,430.70), małe na minusie (-$5,868.25). Wniosek: nie wdrażać.
- Dane: 1488 z 1498 spółek (10 małych bez danych), 0 brakujących. Pobieranie: limit 20 s, 3 próby, `--offline`, `--day`.
- Błąd CON: spółka CON (S&P 600) to zastrzeżona nazwa Windows, pliku `CON.csv.gz` nie da się zapisać. Teraz `_CON.csv.gz` (także PRN, AUX, NUL, COM1-9, LPT1-9).
- Testy: 561 OK (38 w `repo/tests/test_backtest_gap.py`, lokalnie).
- Niepewne: Sharpe, wynik roczny i obsunięcie liczone od rachunku, który przy stratach spada prawie do zera (pozycje stałe 1250 $). Stąd obsunięcie ponad 100% i dodatni Sharpe przy stracie. Werdykt bez zmian; do poprawki (Sharpe od stałego 5000 $), potem ponowne liczenie z `--offline`.
- Błąd przeżywalności: listy indeksów są dzisiejsze, więc wynik jest raczej zawyżony.

Gotowe dla koordynatora

## 2026-12-12 10:12 (czas PL): backtest noc (SPY, 1993-dziś): NO-GO

- Nowe: `bot/backtest_overnight.py` i raport `journal/raport/backtest-overnight-2026-12-12.md`. Pętla, strategia i limity bez zmian.
- Reguła: kupno SPY na zamknięciu, sprzedaż na otwarciu, cały rachunek (5000 $, procent składany), dywidenda w dniu odcięcia.
- Koszt 0,02%: 1993-2005 +40,39%, 2006-2015 -33,32%, 2016-dziś -9,48%; cały okres -0,49% rocznie. SPY kup i trzymaj +10,49% rocznie.
- Sharpe ostatnie 10 lat: noc 0,09, SPY 0,80. Bez kosztów noc +10,05% rocznie, przy 0,05% -14,44% rocznie.
- Wniosek: przewaga nocy jest prawdziwa przed kosztami, ale koszt 0,04% co noc (ok. 9,6% rocznie) ją zjada. Nie wdrażać.
- Testy: 523 OK (26 nowych w `repo/tests/test_backtest_overnight.py`, lokalnie).
- Niepewne: 2,8% sesji ma podejrzane otwarcie (głównie przed 2000 r.); zostały w wyniku.

Gotowe dla koordynatora

## 2026-12-11 18:36 ET: raport tygodnia (automat)

- Plik `journal/raport/2026-12-11.md`, Issue "Raport tygodnia 2026-12-11".
- Tydzień: 17 transakcji, -$175.93 (-3.52%), SPY -3.13%. Od startu: 51 transakcji, -$183.97 (-3.68%).
- Dni sesji bez problemów technicznych: 3 z 5.
- Do decyzji: Pętla nie działała przed 9:30 w 2 z 5 dni sesji (2026-12-10: pierwszy krok brak, 2026-12-11: pierwszy krok brak).
- Do decyzji: Transakcje ze złamanym stopem w tym tygodniu: 7.
- Do decyzji: Tydzień -3.52% wobec SPY -3.13%.

Gotowe dla koordynatora

## 2026-12-10 20:35 (czas PL): backtest in-play (S&P 500): NO-GO

- Nowe: `bot/backtest_inplay.py` i raport `journal/raport/backtest-inplay-2026-12-10.md`. Pętla, universe i limity bez zmian.
- 44 sesje (7.10-9.12), po kosztach: in-play 139 transakcji, -$506.42 (-10,13%, -0,89R na transakcję); ORB 257 transakcji, -$564.31 (-11,29%); SPY -6,97%.
- In-play traci w obu połowach (-$300.29, -$206.13) i w każdym wariancie, także bez poślizgu (-$327.00).
- 96 ze 139 transakcji to stop już w słupku wejścia. Wariant łagodny też traci (-$200.89). Wniosek: nie wdrażać.
- Testy: 497 OK (37 nowych, lokalnie). `test_repo.py` dopuszcza teraz folder `repo/cache`.
- Niepewne: Yahoo czasem daje wolumen 0 na otwarciu, więc pominięto 19% par spółka-dzień. Brak danych jednej spółki (VYLR).
- Niepewne: symulacja ORB ma tylko 26 z 50 wejść wspólnych z dziennikiem (wynik zbliżony: -$139.80 wobec -$169.12).

Gotowe dla koordynatora

## 2026-12-10 19:50 (czas PL): backtest momentum (SPY, QQQ): NO-GO

- Nowe: `bot/backtest_momentum.py` i raport `journal/raport/backtest-momentum-2026-12-10.md`. Pętla, strategia ORB i limity bez zmian.
- Yahoo: słupki 1h od 9:30 ET, ostatni to 15:30-16:00 ET w każdej pełnej sesji. Kupno na końcu słupka 14:30-15:30.
- Reguła po kosztach: 785 transakcji, 25% zyskownych, -$1023.58 (-20,47%), Sharpe -5,28. SPY kup i trzymaj: +52,60%, Sharpe 0,99.
- Strata w każdym roku: -$423.30, -$311.87, -$288.40. Bez poślizgu też strata: -$42.86. Wariant odwrotny (kupno): -$712.78.
- Wniosek: reguła nie ma przewagi, nie wdrażać.
- Testy: 460 OK (26 nowych w `repo/tests/test_backtest_momentum.py`, lokalnie).
- Uwaga: Yahoo dał prawie 3 lata (729 sesji), więc oceniono 3 lata zamiast 2; werdykt dla samych lat 1 i 2 jest taki sam.

Gotowe dla koordynatora

## 2026-12-09 23:00 (czas PL): resim na słupkach 5-min (zastępuje wersję 1-min)

- Pętla `paper-bot` nadal wyłączona, raport tygodniowy włączony. Strategia i limity bez zmian.
- `bot/resim.py`: słupki 5-min, od słupka wejścia, najpierw stop, potem cel. Raport `journal/raport/resim-2026-12-09.md` nadpisany.
- 51 transakcji: obecnie -$183.97 (-3,61 $ i -0,26R na transakcję), przeliczone -$191.13 (-3,75 $ i -0,29R). SPY +0,83%.
- Spóźnione stopy kosztowały $30.59 (17% straty), ale zlecenia zabrałyby 2 zyski (UPS, NKE): -$46.30.
- Wniosek: strata wynika ze strategii. Dane 1-min dały prawie to samo (-$190.94).
- Testy: 434 OK (25 w `test_resim.py`, lokalnie w `repo/`).
- Niepewne: 5 transakcji zmieniło rodzaj wyjścia, czasem o 1-2 centy; suma jest przybliżona.

Gotowe dla koordynatora

## 2026-12-09 22:45 (czas PL): pętla bota wyłączona, przeliczenie (resim)

- Harmonogram pętli `paper-bot` wyłączony (`gh workflow disable`), raport tygodniowy działa dalej. Strategia i limity bez zmian.
- Nowe: `bot/resim.py` (dane 1-min, poślizg 0,05%) i raport `journal/raport/resim-2026-12-09.md`. Dodano też `STAN-day-trader.md`.
- 51 transakcji: obecnie -$183.97 (-3,68%), przeliczone -$190.94 (-3,82%), SPY +0,83%.
- Złamane stopy (strata ponad 1,1R): 16 → 2.
- Wniosek: spóźnione stopy nie tłumaczą straty, strata wynika ze strategii.
- Testy: 432 OK (23 nowe w `repo/tests/test_resim.py`; `repo/` skopiowane z `C:\day-trader`, nie trafia na GitHuba).
- Niepewne: 5 transakcji zmieniło rodzaj wyjścia, często o 1-2 centy, więc sumę traktować jako przybliżoną.
- Włączenie pętli z powrotem: `gh workflow enable paper-bot.yml`.

Gotowe dla koordynatora

## 2026-12-04 18:28 ET: raport tygodnia (automat)

- Plik `journal/raport/2026-12-04.md`, Issue "Raport tygodnia 2026-12-04".
- Tydzień: 30 transakcji, -$27.14 (-0.54%), SPY -0.03%. Od startu: 34 transakcji, -$8.04 (-0.16%).
- Dni sesji bez problemów technicznych: 5 z 5.
- Do decyzji: Pętla nie działała przed 9:30 w 1 z 5 dni sesji (2026-12-01: pierwszy krok 09:57).
- Do decyzji: Transakcje ze złamanym stopem w tym tygodniu: 9.
- Do decyzji: Tydzień -0.54% wobec SPY -0.03%.

Gotowe dla koordynatora

## 2026-12-01 19:02 ET: raport tygodnia (automat)

- Plik `journal/raport/2026-12-01.md`, Issue "Raport tygodnia 2026-12-01".
- Tydzień: 12 transakcji, $63.60 (+1.27%), SPY +1.47%. Od startu: 16 transakcji, $82.70 (+1.65%).
- Dni sesji bez problemów technicznych: 2 z 2.
- Do decyzji: Pętla nie działała przed 9:30 w 1 z 2 dni sesji (2026-12-01: pierwszy krok 09:57).
- Do decyzji: Transakcje ze złamanym stopem w tym tygodniu: 3.
- Do decyzji: Tydzień +1.27% wobec SPY +1.47%.

Gotowe dla koordynatora

## 2026-12-02 01:00 (czas PL): rozszerzony raport tygodniowy

- Zmieniono: `bot/weekly_report.py` (sekcje Wynik, Technika, Do decyzji, linia końcowa; `--save`), `weekly-report.yml` (zapis `journal/raport/RRRR-MM-DD.md` i wpisu w STATUS.md, commit + push, `contents: write`).
- trader-review bez zmian w kodzie: raport używa jego funkcji (summarize, closed_between, get_spy).
- "Wynik" liczy cały dziennik (jak trader-review), "Technika" tylko pozycje bota.
- "Przed 9:30" = linia "czekam" w logu albo pierwszy krok najpóźniej o 09:30 (stare logi nie mają "czekam").
- Testy: 409 OK (3 nowe w `test_weekly_report.py`).
- Niepewne: workflow ma teraz prawo zapisu do repo (tylko raport i STATUS.md).

Gotowe dla koordynatora

## 2026-12-02 00:51 (czas PL): harmonogram bota i czekanie na otwarcie

- Zmieniono: `paper-bot.yml` cron 13:00 → 11:30 UTC (pętla 1) i 17:30 → 17:00 UTC (pętla 2, przejmuje ok. 17:15 UTC).
- Powód: 1.12 GitHub uruchomił pętlę z ok. 2 h opóźnieniem (start 9:57 ET).
- `bot/loop.py`: przed otwarciem jedna linia "czekam na otwarcie" w logu dnia i sen do 9:30:40 ET, bez pustych kroków; pozostała pozycja bota jest najpierw zamykana krokiem.
- Strategia i limity bez zmian. Dodano zasadę STATUS.md do CLAUDE.md.
- Testy: 406 OK (3 nowe w `test_loop.py`). Próba dry_run na GitHubie (replay 1.12 od 9:20): sukces, 67 kroków, 0 błędów.
- Niepewne: pierwsze prawdziwe uruchomienie z nowym cronem dopiero w najbliższy dzień sesji; GitHub nadal może się spóźniać (teraz ok. 3 h zapasu zimą). Warto sprawdzić log dnia po pierwszej sesji.

Gotowe dla koordynatora
