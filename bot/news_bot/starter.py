#!/usr/bin/env python3
"""Budzik news-bota (GitHub Actions, .github/workflows/news-bot-starter.yml). TYLKO PAPIER.

    python bot/news_bot/starter.py                              # sprawdza i w razie potrzeby uruchamia bota
    python bot/news_bot/starter.py --dry-run                    # tylko pokazuje decyzję
    python bot/news_bot/starter.py --dry-run --now "2026-12-30 08:30"   # decyzja dla czasu NY

Uruchamia news-bot.yml (dry_run=false) dwa razy, gdy sesja NYSE trwa albo do otwarcia
zostało najwyżej 75 min, a żaden prawdziwy news-bot nie pracuje ani nie czeka. Drugi start
czeka w kolejce i przejmuje po limicie 340 min pierwszego. Kalendarz jest ten sam, którego
używa bot (trader-entry); bez TA-Lib, więc bez instalowania paczek. GitHub przez `gh`.
"""

import argparse
import datetime
import importlib.util
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))

_spec = importlib.util.spec_from_file_location(
    "starter_entry", os.path.join(PROJECT, ".claude", "skills", "trader-entry", "entry.py"))
entry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(entry)

WORKFLOW = "news-bot.yml"
DRY_MARK = "(próba)"          # run-name próby w news-bot.yml; API nie pokazuje wejść uruchomienia
BEFORE_OPEN_MINUTES = 75      # bot sam czeka na otwarcie do 90 min
GAP_SECONDS = 20              # odstęp dwóch startów: pierwszy ma zająć kolejkę przed drugim


class StarterError(Exception):
    pass


def session_need(now_utc):
    """(czy bot powinien pracować, opis) według kalendarza NYSE."""
    et = entry.to_eastern(now_utc)
    day = et.date()
    if day.year not in entry.CALENDAR_YEARS:
        return False, "kalendarz NYSE w trader-entry nie obejmuje %d: trzeba go uzupełnić" % day.year
    sess = entry.session(day)
    if not sess:
        return False, "brak sesji (%s)" % entry.trading_day(day)[1]
    opens, closes = (datetime.datetime.combine(day, t) for t in sess)
    if et >= closes:
        return False, "po sesji (koniec %s ET)" % entry.hm(sess[1])
    if et >= opens:
        return True, "sesja trwa do %s ET" % entry.hm(sess[1])
    if opens - et <= datetime.timedelta(minutes=BEFORE_OPEN_MINUTES):
        return True, "do otwarcia %d min" % ((opens - et).total_seconds() // 60)
    return False, "do otwarcia ponad %d min" % BEFORE_OPEN_MINUTES


def real_active(runs):
    """Niezakończone uruchomienia prawdziwego bota (pracujące i czekające), bez prób."""
    return [r for r in runs if r["status"] != "completed" and DRY_MARK not in (r.get("displayTitle") or "")]


def decide(now_utc, runs):
    """(czy uruchomić bota, powód)."""
    need, why = session_need(now_utc)
    if not need:
        return False, why
    active = real_active(runs)
    if active:
        return False, "%s; news-bot już jest: %s" % (
            why, ", ".join("nr %s %s" % (r.get("number"), r["status"]) for r in active))
    return True, why + "; żaden prawdziwy news-bot nie pracuje ani nie czeka"


def gh(*args):
    r = subprocess.run(["gh"] + list(args), cwd=PROJECT, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise StarterError("gh %s: %s" % (" ".join(args[:3]), (r.stderr or r.stdout).strip()))
    return r.stdout


def list_runs(call=gh):
    return json.loads(call("run", "list", "--workflow", WORKFLOW, "-L", "100",
                           "--json", "number,status,displayTitle"))


def start_twice(call=gh, sleep=time.sleep):
    call("workflow", "run", WORKFLOW, "-f", "dry_run=false")
    sleep(GAP_SECONDS)
    call("workflow", "run", WORKFLOW, "-f", "dry_run=false")


def run(now_utc, dry, call=gh, sleep=time.sleep):
    go, why = decide(now_utc, list_runs(call))
    print("%s ET: %s: %s" % (entry.to_eastern(now_utc).strftime("%Y-%m-%d %H:%M"),
                             "URUCHAMIAM news-bota" if go else "nie uruchamiam", why), flush=True)
    if go and not dry:
        start_twice(call, sleep)
        print("news-bot uruchomiony dwa razy (drugi czeka w kolejce)")
    return go


def main(argv=None):
    ap = argparse.ArgumentParser(description="Budzik news-bota (tylko papier).")
    ap.add_argument("--dry-run", action="store_true", help="tylko pokaż decyzję")
    ap.add_argument("--now", help='czas NY, np. "2026-12-30 08:30" (tylko z --dry-run)')
    a = ap.parse_args(argv)
    try:
        if a.now and not a.dry_run:
            raise StarterError("--now tylko z --dry-run")
        run(entry.parse_now(a.now), a.dry_run)
    except (StarterError, entry.EntryError, ValueError) as e:
        print("BŁĄD: %s" % e)
        return 2
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
