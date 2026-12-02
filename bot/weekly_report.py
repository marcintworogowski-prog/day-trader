#!/usr/bin/env python3
"""Weekly report for the paper bot. Standard library only.

    python bot/weekly_report.py                        # this week (Mon-Sun, New York), to the screen
    python bot/weekly_report.py --now "2026-11-27 17:30"
    python bot/weekly_report.py --out report.md --title-out title.txt     # for the GitHub workflow
    python bot/weekly_report.py --save                 # also journal/raport/YYYY-MM-DD.md and STATUS.md

The numbers come from trader-review (its weekly summary and its summarize /
closed_between / get_spy) over journal/trades.csv. The technical facts come from
the bot's log, journal/log/YYYY-MM-DD.txt.

Sections: "Wynik" (a table per day, then the week and everything since the bot
started, against buy & hold SPY), the trader-review summary, "Technika" (one row per
session day), the days the bot did not fully work, and "Do decyzji" (up to 3 facts,
no advice). Without --save nothing is written but --out / --title-out. --save writes
the report to journal/raport/YYYY-MM-DD.md and puts a short entry on top of STATUS.md;
a second run on the same day replaces both.
"""

import argparse
import contextlib
import datetime
import io
import os
import re
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_bot  # noqa: E402

entry, review = paper_bot.entry, paper_bot.review
BOT_START = paper_bot.BOT_START      # no logs are expected before this day
MAX_GAP_MINUTES = 30                         # steps every 5 minutes; GitHub may be late
STATUS_HEAD = "# Status\n\nNajnowszy wpis na górze. Każdy wpis maks. 10 linii.\n"
AUTO = "raport tygodnia (automat)"
DONE = "Gotowe dla koordynatora"
LINE = re.compile(r"^(\d{2}):(\d{2}) (\S+)(.*)$")


def summary(root, today, limits, offline=None):
    """(trader-review's weekly text, number of trades closed in the week)."""
    journal = os.path.join(root, "journal", "trades.csv")
    argv = ["tydzien", "--now", today.isoformat(), "--journal", journal, "--config", limits]
    if offline:
        argv += ["--offline", offline]
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = review.main(argv)
    if code:
        raise paper_bot.BotError(err.getvalue().strip() or "trader-review nie policzył tygodnia")
    start, end = review.week_of(today)
    return out.getvalue().rstrip(), len(review.closed_between(review.load(journal), start, end))


def day_problems(day, text, until):
    """What went wrong on one trading day. `until` is the New York time the day is judged up to."""
    o, c = entry.session(day)
    opens, closes = datetime.datetime.combine(day, o), datetime.datetime.combine(day, c)
    limit = min(closes, until)
    if text is None:
        return ["brak logu, bot nie wykonał żadnego kroku w sesji"]
    out, steps, errors, data = [], [], 0, 0
    for line in text.splitlines():
        m = LINE.match(line)
        if not m:
            continue
        kind, rest = m.group(3), m.group(4)
        if kind == "KROK":
            steps.append(datetime.datetime.combine(day, datetime.time(int(m.group(1)), int(m.group(2)))))
            bad = re.search(r"błędy danych: (\d+)", rest)
            data += bool(bad and int(bad.group(1)))
        elif kind == "BŁĄD":
            errors += 1
        if "zamknięcie po sesji" in rest:
            out.append("pozycja zamknięta dopiero po sesji (krok przed końcem sesji nie zadziałał)")
    if errors:
        out.append("błędy ceny otwartej pozycji: %d" % errors)
    if data:
        out.append("kroki z błędami danych (Yahoo): %d" % data)
    if not steps:
        out.append("brak kroków w sesji")
        return out
    marks = [opens] + sorted(steps) + [limit]
    gaps = [(int((b - a).total_seconds() // 60), a, b) for a, b in zip(marks, marks[1:])]
    long = [g for g in gaps if g[0] > MAX_GAP_MINUTES]
    if long:
        worst = max(long, key=lambda g: g[0])
        out.append("pominięte kroki: %d przerw(y) ponad %d min, najdłuższa %d min (%s do %s ET)" % (
            len(long), MAX_GAP_MINUTES, worst[0], worst[1].strftime("%H:%M"), worst[2].strftime("%H:%M")))
    return out


def session_days(today, now_local):
    """Trading days of the week up to today (not before the bot started) whose session has begun."""
    start, end = review.week_of(today)
    out = []
    day = max(start, BOT_START)
    while day <= min(end, today):
        if entry.trading_day(day)[0] and now_local >= datetime.datetime.combine(day, entry.session(day)[0]):
            out.append(day)
        day += datetime.timedelta(days=1)
    return out


def read_log(root, day):
    path = os.path.join(root, "journal", "log", day.isoformat() + ".txt")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def bad_days(root, today, now_local):
    """[(day, [problem])] for the trading days of the week so far."""
    out = []
    for day in session_days(today, now_local):
        problems = day_problems(day, read_log(root, day), now_local)
        if problems:
            out.append((day, problems))
    return out


def all_rows(root):
    path = os.path.join(root, "journal", "trades.csv")
    return review.load(path) if os.path.exists(path) else []


def bot_rows(rows):
    return [r for r in rows if r["notatka"].startswith(paper_bot.BOT_TAG)]


# ---------------------------------------------------------------- Technika

def technique(day, text, rows, now_local):
    """Facts about one session day, from its log and the bot's rows in the journal."""
    o, c = entry.session(day)
    opens, closes = datetime.datetime.combine(day, o), datetime.datetime.combine(day, c)
    steps, waited, first, data_steps, data_total = [], None, None, 0, 0
    for line in (text or "").splitlines():
        m = LINE.match(line)
        if not m:
            continue
        t = datetime.datetime.combine(day, datetime.time(int(m.group(1)), int(m.group(2))))
        if m.group(3) == "czekam":
            waited = waited or t
            continue
        first = min(first, t) if first else t
        if m.group(3) == "KROK":
            steps.append(t)
            bad = re.search(r"błędy danych: (\d+)", m.group(4))
            if bad and int(bad.group(1)):
                data_steps += 1
                data_total += int(bad.group(1))
    steps.sort()
    if steps:
        first = min(first, steps[0])
    gap = max([int((b - a).total_seconds() // 60) for a, b in zip(steps, steps[1:])] or [0])
    # a step logged 09:30 ran in the open minute (09:30:40), so the loop was already up
    ready = bool(waited and waited < opens) or bool(first and first <= opens)
    iso = day.isoformat()
    opened = [r for r in rows if r["data"].strip() == iso]
    if now_local < closes:
        flat = "sesja trwa"
    elif any(not r["wyjscie"].strip() or r["data_wyjscia"].strip() != iso or "zamknięcie po sesji" in r["notatka"]
             for r in opened):
        flat = "NIE"
    else:
        flat = "tak" if opened else "tak (brak pozycji)"
    broken = sum(1 for r in rows if r["data_wyjscia"].strip() == iso and "zlamany-stop" in r["bledy"].split("|"))
    return {"day": day, "log": text is not None, "first": first, "waited": waited, "ready": ready,
            "steps": len(steps), "gap": gap, "data_steps": data_steps, "data_total": data_total,
            "flat": flat, "broken": broken}


def technique_lines(facts):
    lines = ["## Technika", "",
             "| dzień | pierwszy krok (ET) | przed 9:30 | kroki | największa przerwa | błędy danych "
             "| pozycje zamknięte przed końcem sesji | złamany stop |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for f in facts:
        ready = "tak" if f["ready"] else "NIE"
        if f["waited"]:
            ready += " (czekała od %s)" % f["waited"].strftime("%H:%M")
        lines.append("| %s | %s | %s | %d | %s | %s | %s | %d |" % (
            f["day"], f["first"].strftime("%H:%M") if f["first"] else ("brak logu" if not f["log"] else "-"),
            ready, f["steps"], "%d min" % f["gap"] if f["steps"] > 1 else "-",
            "%d kroków (razem %d)" % (f["data_steps"], f["data_total"]) if f["data_steps"] else "0",
            f["flat"], f["broken"]))
    if not facts:
        lines.append("| brak dni sesji | | | | | | | |")
    lines += ["", "Przed 9:30: czy pętla działała przed otwarciem (linia \"czekam\" w logu albo pierwszy krok najpóźniej o 09:30)."]
    return lines


# ---------------------------------------------------------------- Wynik

def money(x):
    return review.money(x)


def spy_pct(start, end, offline):
    try:
        return float(review.get_spy(start, end, offline)[0])
    except review.ReviewError:
        return None


def result_lines(rows, today, days, budget, offline):
    """(lines of the "Wynik" section, {"week": ..., "all": ...} numbers)."""
    lines = ["## Wynik", "", "| dzień | transakcje (zysk / strata) | wynik $ |", "| --- | --- | --- |"]
    for day in days:
        t = review.closed_between(rows, day, day)
        lines.append("| %s | %d (%d / %d) | %s |" % (
            day, len(t), sum(1 for x in t if x["usd"] > 0), sum(1 for x in t if x["usd"] < 0),
            money(sum((x["usd"] for x in t), Decimal(0)))))
    if not days:
        lines.append("| brak dni sesji | | |")
    start, end = review.week_of(today)
    week_from = max(start, BOT_START)
    lines += ["", "| okres | transakcje | % wygranych | średni zysk | średnia strata | wynik $ | wynik % "
              "| SPY kup i trzymaj | różnica |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    nums = {}
    for key, name, a in (("week", "tydzień od %s" % week_from, week_from),
                         ("all", "łącznie od %s" % BOT_START, BOT_START)):
        s = review.summarize(review.closed_between(rows, a, end))
        pct = float(s["total"] / budget * 100)
        spy = spy_pct(a, min(end, today), offline)
        lines.append("| %s | %d | %s | %s | %s | %s | %+.2f%% | %s | %s |" % (
            name, s["n"], "%.1f%%" % s["win_pct"] if s["n"] else "-",
            money(s["avg_win"]) if s["wins"] else "brak", money(s["avg_loss"]) if s["losses"] else "brak",
            money(s["total"]), pct, "%+.2f%%" % spy if spy is not None else "brak danych",
            "%+.2f pkt proc." % (pct - spy) if spy is not None else "-"))
        nums[key] = dict(s, pct=pct, spy=spy)
    lines += ["", "Cały dziennik (bot i transakcje ręczne). Wynik %% liczony od budżetu %s. Bez prowizji i podatków. Tylko papier." % money(budget)]
    return lines, nums


# ---------------------------------------------------------------- Do decyzji

def decisions(facts, nums):
    """Up to 3 plain facts, most important first. No advice and no code changes."""
    out = []
    late = [f for f in facts if not f["ready"]]
    if late:
        out.append("Pętla nie działała przed 9:30 w %d z %d dni sesji (%s)." % (
            len(late), len(facts), ", ".join("%s: pierwszy krok %s" % (
                f["day"], f["first"].strftime("%H:%M") if f["first"] else "brak") for f in late)))
    notflat = [str(f["day"]) for f in facts if f["flat"] == "NIE"]
    if notflat:
        out.append("Pozycje niezamknięte przed końcem sesji: %s." % ", ".join(notflat))
    broken = sum(f["broken"] for f in facts)
    if broken:
        out.append("Transakcje ze złamanym stopem w tym tygodniu: %d." % broken)
    gaps = [f for f in facts if f["gap"] > MAX_GAP_MINUTES]
    if gaps:
        out.append("Przerwy między krokami ponad %d min: %s." % (
            MAX_GAP_MINUTES, ", ".join("%s (%d min)" % (f["day"], f["gap"]) for f in gaps)))
    data = [f for f in facts if f["data_steps"]]
    if data:
        out.append("Kroki z błędami danych: %d w %d dniach." % (sum(f["data_steps"] for f in data), len(data)))
    w = nums["week"]
    if w["spy"] is not None and w["pct"] < w["spy"]:
        out.append("Tydzień %+.2f%% wobec SPY %+.2f%%." % (w["pct"], w["spy"]))
    a = nums["all"]
    if a["n"] < review.SMALL_SAMPLE:
        out.append("Od startu %d zamkniętych transakcji, mniej niż %d: za mało na wnioski." % (
            a["n"], review.SMALL_SAMPLE))
    return out[:3]


# ---------------------------------------------------------------- the report

def build(root, now_utc, limits, offline=None):
    """(title, Markdown body, lines of the STATUS.md entry)."""
    local = entry.to_eastern(now_utc)
    today = local.date()
    if today.year not in entry.CALENDAR_YEARS:
        raise paper_bot.BotError("kalendarz NYSE jest tylko na lata 2026-2027")
    budget = review.read_config(limits)["budget"]
    text, n = summary(root, today, limits, offline)
    days = session_days(today, local)
    rows = all_rows(root)              # "Wynik": the whole journal, like trader-review's summary
    facts = [technique(d, read_log(root, d), bot_rows(rows), local) for d in days]
    result, nums = result_lines(rows, today, days, budget, offline)
    lines = result + [""]
    if n == 0:
        lines += ["**Brak transakcji zamkniętych w tym tygodniu.**", ""]
    lines += ["### Podsumowanie trader-review", "", "```text", text, "```", ""]
    lines += technique_lines(facts) + ["", "### Dni, w których bot nie zadziałał w pełni", ""]
    bad = bad_days(root, today, local)
    for day, problems in bad:
        lines.append("- **%s**: %s" % (day.isoformat(), "; ".join(problems)))
    if not bad:
        lines.append("Brak problemów w logach.")
    if review.week_of(today)[0] < BOT_START <= today:
        lines += ["", "Bot działa od %s, wcześniejsze dni nie są oceniane." % BOT_START.isoformat()]
    todo = decisions(facts, nums)
    lines += ["", "## Do decyzji", ""] + ["- " + d for d in todo]
    if not todo:
        lines.append("Brak punktów do decyzji.")
    lines += ["", "Stan na %s w Nowym Jorku. Tylko papier." % local.strftime("%Y-%m-%d %H:%M"), "", DONE]
    title = "Raport tygodnia %s" % today.isoformat()
    w, a = nums["week"], nums["all"]
    status = ["## %s ET: %s" % (local.strftime("%Y-%m-%d %H:%M"), AUTO), "",
              "- Plik `journal/raport/%s.md`, Issue \"%s\"." % (today, title),
              "- Tydzień: %d transakcji, %s (%+.2f%%), SPY %s." % (
                  w["n"], money(w["total"]), w["pct"], "%+.2f%%" % w["spy"] if w["spy"] is not None else "brak danych"),
              "- Od startu: %d transakcji, %s (%+.2f%%)." % (a["n"], money(a["total"]), a["pct"]),
              "- Dni sesji bez problemów technicznych: %d z %d." % (len(facts) - len(bad), len(facts))]
    status += ["- Do decyzji: " + d for d in todo] or ["- Do decyzji: brak."]
    status += ["", DONE]
    return title, "\n".join(lines) + "\n", status


def save(root, title, body, status):
    """Write journal/raport/YYYY-MM-DD.md and put the entry on top of STATUS.md. Returns the report path.
    A second run on the same day replaces that day's report and its automatic STATUS.md entry."""
    day = title.rsplit(" ", 1)[1]
    folder = os.path.join(root, "journal", "raport")
    os.makedirs(folder, exist_ok=True)
    report = os.path.join(folder, day + ".md")
    with open(report, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# %s\n\n%s" % (title, body))
    path = os.path.join(root, "STATUS.md")
    head, entries = STATUS_HEAD, []
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as fh:
            old = fh.read().replace("\r\n", "\n")
        cut = old.find("\n## ")
        if cut >= 0:
            head = old[:cut].rstrip("\n") + "\n"
            entries = ["## " + e for e in old[cut + 4:].split("\n## ")]
        elif old.strip():
            head = old.rstrip("\n") + "\n"
    entries = [e for e in entries
               if not (e.startswith("## %s " % day) and AUTO in e.split("\n", 1)[0])]
    text = head + "\n" + "\n".join(status) + "\n" + "".join("\n" + e.rstrip("\n") + "\n" for e in entries)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return report


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Weekly report of the paper bot, in Markdown.")
    ap.add_argument("--now", help='pretend it is this New York time: "YYYY-MM-DD HH:MM"')
    ap.add_argument("--root", default=paper_bot.PROJECT, help="folder that holds journal/ and STATUS.md")
    ap.add_argument("--limits", default=os.path.join(paper_bot.HERE, "limits.json"))
    ap.add_argument("--offline", metavar="PATH", help="saved Yahoo chart JSON for SPY (tests)")
    ap.add_argument("--out", help="write the body here")
    ap.add_argument("--title-out", help="write the title here")
    ap.add_argument("--save", action="store_true",
                    help="also write journal/raport/YYYY-MM-DD.md and an entry on top of STATUS.md")
    a = ap.parse_args(argv)
    try:
        title, body, status = build(a.root, entry.parse_now(a.now), a.limits, a.offline)
        for path, text in ((a.out, body), (a.title_out, title)):
            if path:
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
        if a.save:
            report = save(a.root, title, body, status)
            print("Zapisano %s i STATUS.md" % os.path.relpath(report, a.root))
        print("# %s\n\n%s" % (title, body))
        return 0
    except (paper_bot.BotError, entry.EntryError, review.ReviewError, OSError) as e:
        print("weekly_report.py: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
