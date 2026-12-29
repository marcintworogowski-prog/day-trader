# Day trader (tylko papier)

Nauka day tradingu na papierze, z pakietem skilli
[day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill) i własnym
dziennikiem transakcji. Z użytkownikiem rozmawiaj po polsku, prostymi słowami.

## Zasada nr 1: TYLKO PAPIER

- Żadnych prawdziwych zleceń i pieniędzy.
- Nie konfiguruj Alpaki ani innego brokera. Żadnych kluczy API.
- `trader-broker` jest NIEAKTYWNY: nie używaj go ani `ticket.py`, dopóki
  użytkownik wprost tego nie powie. Nie usuwaj blokady z jego SKILL.md.
- `"paper": true` w `trader/config.json` zostaje.
- Inne skille odsyłają na końcu do `/trader-broker`. Zamiast tego zapisz
  transakcję papierową przez `/trader-review`, po "tak" użytkownika.
- Nie dawaj porad inwestycyjnych i nie wymyślaj cen ani danych.

## Bot papierowy (GitHub Actions)

- `bot/paper_bot.py`: jedno uruchomienie = jeden krok. Wybicie z 15-minutowego
  zakresu otwarcia na 100 akcjach z `bot/universe.txt`, stop w połowie zakresu,
  cel 2R, wielkość z trader-budget, każda transakcja przez trader-risk.
- Limity: `bot/limits.json` (bez danych osobowych). `paper` musi być `true`.
- Wielkość = min(50 $ / odległość do stopu, 1250 $ / cena): pozycja maks. 25%
  budżetu (`max_position_pct` 25, `max_order_usd` 1250; po stratach 25% mniejszego
  konta), bez bufora gotówki (`cash_buffer_pct` 0), żeby zmieściły się 4 pozycje.
- Najwyżej 4 otwarte pozycje bota (`max_open_positions`), 6 transakcji dziennie,
  pozycja min. 1000 $ (`min_order_usd`); mniejsze sygnały są pomijane i nie
  zużywają limitu dnia. Przy wielu sygnałach naraz pierwszeństwo ma wolumen.
- Strata dzienna 150 $ to strata ZREALIZOWANA dziś (wynik zamkniętych dzisiejszych
  transakcji, bez ryzyka otwartych). Wejście jest blokowane, gdy ta strata plus
  ryzyko nowej transakcji przekracza 150 $; po stracie 150 $ koniec wejść na dziś.
- Cena wykonania: ostatnia cena, 0,05% na niekorzyść. Stop i cel sprawdzane na
  ostatniej cenie w danym kroku. Sygnał starszy niż 20 min jest pomijany.
- 10 min przed końcem sesji zamyka wszystko. Gdy krok przepadnie, następny
  zamyka pozycję po ostatniej cenie tamtej sesji.
- Stan to `journal/trades.csv`; transakcje bota mają notatkę `[bot]`. Log dnia:
  `journal/log/RRRR-MM-DD.txt`.
- Próba bez zapisu: `python bot/paper_bot.py --dry-run --now "2026-11-24 10:20"`
- Kalendarz NYSE w `trader-entry` kończy się na 2027: potem trzeba go uzupełnić.
- `bot/loop.py`: pętla, krok bota co 5 min (pełne 5 min + 40 s), pierwszy krok
  od razu po starcie. Przed otwarciem (bez otwartych pozycji) pisze do logu dnia
  jedną linię "czekam na otwarcie" i śpi do 9:30:40 ET, bez pustych kroków. Kończy się po sesji (gdy nic nie jest otwarte), w dzień
  bez sesji po jednym kroku, albo po 5 h 45 min. Commit `journal/` po kroku
  z transakcją, poza tym co 30 min i na końcu.
  Próba: `python bot/loop.py --dry-run` (kopia dziennika, bez commita), powtórka:
  `python bot/loop.py --dry-run --now "2026-11-25 15:30"` (bez czekania).
- `.github/workflows/paper-bot.yml`: dwie pętle pon-pt, cron 11:30 UTC (wcześnie,
  bo GitHub potrafi spóźnić start o ~2 h; czeka na otwarcie) i 17:00 UTC (czeka
  w kolejce `concurrency` na koniec pierwszej, ok. 17:15 UTC). Ręcznie: `workflow_dispatch` z `dry_run` i `now`; próba ma
  osobną grupę `concurrency`. GitHub może się spóźniać lub pominąć start.
- `.github/workflows/weekly-report.yml`: w piątek 22:30 UTC i ręcznie uruchamia
  `bot/weekly_report.py` i tworzy Issue "Raport tygodnia RRRR-MM-DD" (ponownie
  tego samego dnia: aktualizuje je). Dni z problemami bierze z logów dnia.
  Z `--save` zapisuje też `journal/raport/RRRR-MM-DD.md` i wpis na górze
  `STATUS.md` (commit + push z workflow, `contents: write`). Sekcje: Wynik (cały
  dziennik, tydzień i od startu, vs SPY), Technika (każdy dzień sesji z logu),
  Do decyzji (maks. 3 fakty) i "Gotowe dla koordynatora".
- Po każdym kroku `bot/dashboard.py` rysuje `journal/dashboard.svg` (pokazany
  w README.md). Poza sesją plik zmienia się tylko wtedy, gdy zmienia się treść.
- Przed ręczną zmianą dziennika `git pull`, po niej commit i `git push`.
- Bot nie używa SEC, brokera ani kluczy. E-mail, `trader/` i `repo/` nie mogą
  trafić na GitHuba. Commity tylko z adresem noreply (ustawiony w tym repo).

## News-bot (papier, osobny od bota ORB)

- `bot/news_bot/news_bot.py`: wiadomości z RSS (Yahoo: indeksy i każda spółka z mapy,
  Google News: 8 zapytań) -> mapa domina `bot/news_map.json` -> kierunek spółki.
  Wejście tylko gdy zgodne: kierunek wiadomości, trend 1d (zamknięcie vs SMA50),
  formacja 1h (TA-Lib, wszystkie CDL; neutralne jak DOJI bez kierunku) i świeca 15m
  (zamknięcie nad maks. / pod min. poprzedniej). Kupno albo sprzedaż krótka.
  Wiadomości w obie strony dla spółki = pomijana. Stop 1 cent za świecą 15m, cel 2R, maks. 5 sesji.
- Limity `bot/news_bot/limits.json`: 250 $, maks. 4 x 62,50 $, akcje ułamkowe, koszt
  0,05% na stronę jako poślizg w cenie. Kontekst SPY, ^VIX, CL=F, GC=F, DX-Y.NYB tylko do odczytu.
- Wyjątek od "tylko biblioteka standardowa": TA-Lib (`bot/news_bot/requirements.txt`,
  gotowe paczki Windows i Linux). Reszta news-bota: biblioteka standardowa.
- Dziennik `journal/news-bot/trades.csv` (wszystkie transakcje), otwarte pozycje
  w `journal/news-bot/state.json` (nadrzędny dla otwartych; commit bota), log
  `journal/news-bot/log/`, raport dnia `journal/news-bot/raport/RRRR-MM-DD.md` (z SPY).
- Dopasowane nagłówki: `journal/news-bot/naglowki/RRRR-MM-DD.csv` (tylko zapis, bez wpływu na
  decyzje): każdy nagłówek + spółka + reguła raz dziennie, nowy wiersz tylko przy zmianie decyzji.
  Decyzja dotyczy spółki w danym kroku; przy braku zgodności to pierwszy brakujący sygnał (1d, 1h, 15m).
  Błąd zapisu idzie tylko do logu dnia.
- Próba: `python bot/news_bot/news_bot.py --scheduled --dry-run --now "2026-12-18 11:00"` (jeden krok),
  `python bot/news_bot/news_bot.py --loop --dry-run --now "2026-12-24 12:15"` (pętla bez czekania, na kopii),
  powtórka sesji: `python bot/news_bot/news_bot.py --replay 2026-12-18`.
- `.github/workflows/news-bot.yml`: pętla w jednym zadaniu (`--loop --commit`), cron
  `7,37 13-20 * * 1-5` UTC. Start do 90 min przed otwarciem czeka na otwarcie, w sesji krok
  co 15 min (kwadrans + 40 s) z commitem i pushem po każdym, po zamknięciu (do 45 min) krok
  końcowy i raport dzienny (raz). Kończy się sama najpóźniej po 340 min (limit zadania 350).
  Zapasowy start czeka w kolejce `concurrency` `news-bot` i przejmuje; nie robi kroku, gdy
  `last_step` w state.json ma mniej niż 10 min. Kod sam sprawdza sesję NYSE (America/New_York,
  święta, krótsze sesje). Push odrzucony: jeden `pull --rebase` i ponowny push, bez force.
  Ręcznie: `workflow_dispatch` z `dry_run` (domyślnie true, osobna grupa `news-bot-dry`)
  i `now`. Testy: `repo/tests/test_news_bot.py`.
- Budzik w chmurze: `.github/workflows/news-bot-starter.yml` + `bot/news_bot/starter.py`. Czeka
  60 min w środowisku GitHub `news-bot-zegar` (wait_timer, bez sekretów i bez deploymentów),
  sprawdza kalendarz NYSE i uruchamia `news-bot.yml` dwa razy z `dry_run=false`, gdy sesja trwa
  albo do otwarcia jest najwyżej 75 min, a żaden prawdziwy news-bot nie pracuje ani nie czeka
  (próby poznaje po nazwie uruchomienia "(próba)"). Na końcu uruchamia sam siebie; zapasowy cron
  `23 * * * *`. Jeden łańcuch dzięki `concurrency` (uruchomienia "cancelled" są normalne).
  Wyłączenie: `gh workflow disable news-bot-starter.yml`, potem `gh run cancel <id czekającego>`.
  Włączenie: `gh workflow enable news-bot-starter.yml` i `gh workflow run news-bot-starter.yml`.
  Decyzja na sucho: `python bot/news_bot/starter.py --dry-run --now "2026-12-30 08:30"`.
  Testy: `repo/tests/test_starter.py`.
- Raport dnia ma linię "kroki dziś: X z Y oczekiwanych": kwadranse z krokiem (`steps`
  w state.json), Y = 27 w pełnej sesji (26 kwadransów + krok końcowy), 15 w krótszej.

## Raporty i STATUS.md (stała zasada)

- Po każdym zadaniu, które zmienia repo, dopisz NA GÓRZE `STATUS.md` wpis:
  data i godzina, co zmieniono, wynik testów, co niepewne / czego potrzebujesz
  od użytkownika (maks. 10 linii, po polsku). Commituj `STATUS.md` razem ze zmianą.
- Każdy raport (w czacie i w `STATUS.md`) kończ osobną linią:
  "Gotowe dla koordynatora".

## Jak pracować

- Nie wychodź poza `C:\day-trader`. Uruchamiaj wszystko z tego folderu.
- Zawsze `python`, nigdy `python3` (nawet gdy SKILL.md pisze inaczej).
- Tylko biblioteka standardowa, Python 3.8+.
- Testy (bez `-t repo`, bo `tests` nie ma `__init__.py`):
  `python -m unittest discover -s repo/tests`

## Foldery

| folder | co |
| --- | --- |
| `.claude/skills/` | skille, których używa Claude |
| `repo/` | sklonowane repo; własne pliki: `repo/tests/test_review.py`, `test_bot.py`, `test_weekly_report.py`, `test_dashboard.py`, `test_loop.py`, `test_news_bot.py`, `test_starter.py` (nie ma ich na GitHubie) |
| `bot/` | bot papierowy, limity, lista akcji |
| `trader/` | `config.json` i pliki robocze skilli (dane osobowe, nie publikuj) |
| `journal/trades.csv` | dziennik transakcji |

## Skille

| skill | co robi |
| --- | --- |
| `trader-scanner` | szuka układów na wykresach |
| `trader-news` | wiadomości i raporty 8-K |
| `trader-entry` | mówi, kiedy jest sygnał wejścia |
| `trader-exit` | stop i cel przed wejściem |
| `trader-timemachine` | symulacja możliwych wyników |
| `trader-budget` | wielkość pozycji |
| `trader-risk` | sprawdza limity |
| `trader-alerts` | alerty cenowe |
| `trader-analyst` | raporty finansowe spółek |
| `trader-pelosi` | transakcje członków Kongresu |
| `trader-review` | własny: dziennik i podsumowanie tygodnia |
| `trader-broker` | NIEAKTYWNY |

Kolejność: scanner, news, entry, exit, timemachine, budget, risk, review.
