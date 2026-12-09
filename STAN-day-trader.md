# STAN PROJEKTU – Day-trader (bot papierowy)
Stan na: 2026-12-09, wieczór

## STAN TECHNICZNY
- Repo (publiczne): github.com/marcintworogowski-prog/day-trader; lokalnie: C:\Users\Marcin\Projekty\day-trader
- Bot: GitHub Actions, pętla co 5 min w sesji NYSE; cron 11:30 i 17:00 UTC (start ok. 1,5–2 h przed otwarciem); kalendarz NYSE w kodzie
- Strategia: wybicie z zakresu otwarcia (ORB, pierwsze 15 min), ok. 100 płynnych akcji USA (bot/universe.txt), wybór sygnałów wg wolumenu
- Limity (bot/limits.json): budżet 5000 $ (fikcyjny), maks. strata 50 $/transakcję, maks. 150 $ straty zrealizowanej dziennie, pozycja maks. 25% (1250 $), min. 1000 $, maks. 4 pozycje naraz, maks. 6 transakcji dziennie, poślizg 0,05%, bufor gotówki 0%
- Skille w .claude/skills: 11 z repo Jakeschincariol/day-trader-skill + trader-review (dziennik). Bot używa: scanner, entry, exit, budget, risk, review. Broker zablokowany.
- Raporty: weekly-report (piątek 22:30 UTC) → Issue + journal/raport/RRRR-MM-DD.md + STATUS.md; panel journal/dashboard.svg na stronie repo
- Testy: 406 OK (ostatni wpis STATUS 02.12); testy lokalne w repo\tests (nie na GitHubie)
- Technika od 02.12: bez błędów danych, start przed 9:30 ET codziennie

## WYNIKI (od 25.11.2026)
- 51 transakcji, 16 zyskownych (31%), -183,97 $ (-3,7%), średnio -0,27R na transakcję
- Tydzień 30.11–4.12: 30 transakcji, -27,14 $ (SPY -0,03%)
- 7–9.12: 17 transakcji, 2 zyskowne, -175,93 $
- Złamany stop (strata większa niż plan, przez sprawdzanie co 5 min): 9 razy w tygodniu 30.11–4.12

## PLAN
1. Punkt decyzji (50 transakcji) osiągnięty: strategia ORB w obecnej formie = nie działa.
2. Rekomendacja koordynatora (czeka na „tak”): wstrzymać harmonogram bota + bot\resim.py – przeliczenie 51 transakcji tak, jakby stop i cel były prawdziwymi zleceniami (raport journal\raport\resim-2026-12-09.md).
3. Następna strategia: najpierw backtest na kilku latach danych historycznych, dopiero potem papier.
4. Kolejność rozwoju (po działającej strategii): news → filtr warunków rynkowych → wiadomości geostrategiczne z oceną wiarygodności → formacje świecowe (każde po backteście).

## OTWARTE SPRAWY
- Przeliczenie „realistyczne” (resim) z 05.12 nie zostało wykonane – brak pliku w repo.
- Nie wiadomo, ile strat wynika z symulacji stopów, a ile ze strategii.

## DO ZROBIENIA PRZEZ WŁAŚCICIELA
- Decyzja tak/nie: wstrzymanie bota + resim.
- Założenie projektu „Day-trader – koordynacja” w Claude (instrukcje + ten plik w wiedzy projektu).

## DECYZJE
- 25.11: osobny projekt (bez związku z Trader-akcje i Laboratorium strategii); tylko papier, fikcyjny budżet.
- 25.11: bot w chmurze (GitHub Actions), bo komputer nie zawsze włączony; 26.11 repo publiczne (darmowe minuty), sprawdzone: brak e-maila i config.json w historii.
- 27.11: pozycja maks. 25% budżetu, 4 pozycje, 6 transakcji dziennie; strata dzienna liczona z faktycznych strat.
- 02.12: start pętli 11:30 UTC; STATUS.md + linia „Gotowe dla koordynatora”; raport tygodniowy liczy automat, koordynator weryfikuje.
- 05.12: początek sesji git pull; koniec – pull --rebase + commit + push dopisywane do ostatniego polecenia dla Code.
- Security-audit (Cloudflare) – obowiązkowo przed ewentualnym podłączeniem prawdziwego brokera.

## ZASADY
- Tylko papier; broker, klucze API i prawdziwe pieniądze tylko po audycie i osobnym „tak”.
- E-mail właściciela (podpis SEC) nigdy w repo ani w chmurze.
- Jedna zmiana naraz, min. tydzień testu; nic nie zmieniać w trakcie tygodnia poza błędami technicznymi.
- Nigdy ręczny prawdziwy przebieg bota w trakcie pętli (tylko dry_run).

## JAK KONTYNUOWAĆ
- „sprawdź bota” / „sprawdź tydzień”: koordynator czyta STATUS.md, journal/raport, trades.csv i logi z GitHuba (przeglądarka wbudowana, właściciel zalogowany) i daje jedną rekomendację tak/nie.
- Praca w Code: PowerShell → cd C:\Users\Marcin\Projekty\day-trader → git pull → claude; polecenie dla Code w jednej linii; na końcu ostatniego polecenia: git pull --rebase, commit i push.
