# Status

Najnowszy wpis na górze. Każdy wpis maks. 10 linii.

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
