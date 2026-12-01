# Status

Najnowszy wpis na górze. Każdy wpis maks. 10 linii.

## 2026-12-02 00:51 (czas PL): harmonogram bota i czekanie na otwarcie

- Zmieniono: `paper-bot.yml` cron 13:00 → 11:30 UTC (pętla 1) i 17:30 → 17:00 UTC (pętla 2, przejmuje ok. 17:15 UTC).
- Powód: 1.12 GitHub uruchomił pętlę z ok. 2 h opóźnieniem (start 9:57 ET).
- `bot/loop.py`: przed otwarciem jedna linia "czekam na otwarcie" w logu dnia i sen do 9:30:40 ET, bez pustych kroków; pozostała pozycja bota jest najpierw zamykana krokiem.
- Strategia i limity bez zmian. Dodano zasadę STATUS.md do CLAUDE.md.
- Testy: 406 OK (3 nowe w `test_loop.py`). Próba dry_run na GitHubie (replay 1.12 od 9:20): sukces, 67 kroków, 0 błędów.
- Niepewne: pierwsze prawdziwe uruchomienie z nowym cronem dopiero w najbliższy dzień sesji; GitHub nadal może się spóźniać (teraz ok. 3 h zapasu zimą). Warto sprawdzić log dnia po pierwszej sesji.

Gotowe dla koordynatora
