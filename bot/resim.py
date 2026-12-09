#!/usr/bin/env python3
"""What if the bot's stops and targets had been real orders? Standard library only.

    python bot/resim.py                          # the report, to the screen
    python bot/resim.py --save 2026-12-09        # also journal/raport/resim-2026-12-09.md

The bot looks at the price every 5 minutes, so it can sell well past its stop. This
replays every closed trade of journal/trades.csv on Yahoo 5-minute bars (high/low) with
the stop and the target working as orders. It reads the journal and the logs and changes
neither; strategy and limits are not touched.

Rules:
- Entry price, size, stop and target: from the journal. Entry time: from the log.
- From the bar that holds the entry: first the stop (low at or under it), then the target
  (high at or over it). A bar that touches both counts as the stop.
- The sale is at the stop or target price; a later bar that opens under the stop sells at its open.
  (The entry bar may open before the entry, so its open is not a gap.)
- Every sale costs 0.05% and is rounded down to the cent (paper_bot.sell_fill).
- Neither touched: a trade the bot held to the end keeps its real exit; one the bot
  sold at the stop or target is sold 10 minutes before the close instead.

Yahoo keeps 5-minute bars for about 60 days: an older trade cannot be replayed.
"""

import argparse
import datetime
import os
import re
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_bot  # noqa: E402

entry, review = paper_bot.entry, paper_bot.review
DONE = "Gotowe dla koordynatora"
LOG_LINE = re.compile(r"^(\d{2}):(\d{2}) (WEJŚCIE|WYJŚCIE) (\S+) \S+ szt\. po (\d+(?:\.\d+)?)[ ,]")
BAR = 5                # minutes
OUTSIDE = 0.003        # an entry this far outside its bar's range means the data do not match


class ResimError(Exception):
    pass


# ---------------------------------------------------------------- data

def log_times(text, day):
    """{(kind, ticker, price): New York time} from one day's log."""
    out = {}
    for line in text.splitlines():
        m = LOG_LINE.match(line)
        if m:
            t = datetime.datetime.combine(day, datetime.time(int(m.group(1)), int(m.group(2))))
            out[(m.group(3), m.group(4), Decimal(m.group(5)))] = t
    return out


def read_log(root, day):
    path = os.path.join(root, "journal", "log", day.isoformat() + ".txt")
    try:
        with open(path, encoding="utf-8") as fh:
            return log_times(fh.read(), day)
    except OSError:
        return {}


def day_bars(sym, day, offline=None):
    """The session's 5-minute bars: [{t: New York time, o, h, l, c}]."""
    o, c = (datetime.datetime.combine(day, x) for x in entry.session(day))
    if offline:
        text = entry.read_text(os.path.join(offline, "%s-%s.json" % (sym, day)))
    else:
        text = entry.yahoo_get("/v8/finance/chart/%s?period1=%d&period2=%d&interval=5m" % (
            entry.yahoo_symbol(sym), entry.ts_of(entry.eastern_to_utc(o)), entry.ts_of(entry.eastern_to_utc(c))))
    ch = entry.parse_chart(text, sym)
    if ch["meta"].get("dataGranularity") not in (None, "5m"):
        raise ResimError("%s %s: to nie są dane 5-min" % (sym, day))
    out = []
    for b in ch["bars"]:
        t = entry.to_eastern(entry.utc_of(b["t"]))
        if o <= t < c:                       # Yahoo appends the newest price, also from another day
            out.append(dict({k: round(b[k], 4) for k in "ohlc"}, t=t))
    if not out:
        raise ResimError("%s %s: brak danych 5-min" % (sym, day))
    return sorted(out, key=lambda b: b["t"])


# ---------------------------------------------------------------- the rule

def walk(bars, stop, target, start, end, easy=False):
    """The first order hit by a bar starting in [start, end): (kind, price, bar, both) or None.
    The bar at `start` holds the entry. `easy` gives a bar that touches both to the target."""
    for b in bars:
        if not start <= b["t"] < end:
            continue
        hit_stop, hit_target = b["l"] <= stop, b["h"] >= target
        price = stop if b["t"] == start else min(stop, b["o"])
        if hit_stop and not (easy and hit_target and price == stop):
            return "stop", price, b, hit_target
        if hit_target:
            return "cel", target, b, hit_stop
    return None


def old_kind(note):
    """How the bot closed the trade, from the journal's note."""
    tail = note.rsplit(" / ", 1)[-1].strip()
    return tail if tail in ("stop", "cel") else "koniec"


def replay(row, bars, times, easy=False):
    """One journal row -> the numbers before and after. Raises ResimError without an entry time."""
    what = "transakcja %s" % row["id"]
    e, s, t, x, n = (review.number(row[k], what) for k in ("wejscie", "stop", "cel", "wyjscie", "wielkosc"))
    day = review.parse_date(row["data"], what)
    entered = times.get(("WEJŚCIE", row["ticker"], e))
    if entered is None:
        raise ResimError("%s (%s): brak godziny wejścia w logu" % (what, row["ticker"]))
    was = old_kind(row["notatka"])
    close = datetime.datetime.combine(day, entry.session(day)[1])
    flat = close - datetime.timedelta(minutes=paper_bot.FLAT_MINUTES)
    if was == "koniec":
        flat = min(close, times.get(("WYJŚCIE", row["ticker"], x), flat))
    first = entered.replace(minute=entered.minute // BAR * BAR)
    hit = walk(bars, float(s), float(t), first, flat, easy)
    gap = both = False
    if hit:
        kind, price, bar, both = hit
        when, gap = bar["t"], kind == "stop" and price < float(s)
        fill = paper_bot.sell_fill(price)
    elif was == "koniec":
        kind, when, fill = "koniec", flat, x
    else:
        later = [b for b in bars if b["t"] >= flat]
        kind, when = "koniec", flat
        fill = paper_bot.sell_fill(later[0]["o"] if later else bars[-1]["c"])
    usd0, r0 = review.result(e, s, x, n)
    usd1, r1 = review.result(e, s, fill, n)
    free = review.result(e, s, Decimal(repr(price)), n)[0] if hit and kind == "cel" else usd1
    at = [b for b in bars if b["t"] == first]
    odd = bool(at) and not at[0]["l"] * (1 - OUTSIDE) <= float(e) <= at[0]["h"] * (1 + OUTSIDE)
    return {"id": row["id"], "day": day, "ticker": row["ticker"], "entered": entered, "when": when,
            "was": was, "now": kind, "exit0": x, "exit1": fill, "usd0": usd0, "usd1": usd1, "usd1_free": free, "r0": r0, "r1": r1,
            "gap": gap, "both": both, "odd": odd, "in_entry": bool(hit) and when == first, "past0": was == "stop" and x < s}


def replay_all(root, offline=None, easy=False, cache=None):
    """([result], [why a trade is left out])."""
    out, skipped, cache = [], [], {} if cache is None else cache
    for row in review.load(os.path.join(root, "journal", "trades.csv")):
        if not row["wyjscie"].strip():
            skipped.append("transakcja %s (%s): nadal otwarta" % (row["id"], row["ticker"]))
            continue
        try:
            day = review.parse_date(row["data"], "transakcja %s" % row["id"])
            if row["data_wyjscia"] != row["data"] or not entry.session(day):
                raise ResimError("transakcja %s (%s): nie z jednej sesji" % (row["id"], row["ticker"]))
            key = (row["ticker"], day)
            if key not in cache:
                cache[key] = day_bars(row["ticker"], day, offline)
            out.append(replay(row, cache[key], read_log(root, day), easy))
        except (ResimError, entry.EntryError, OSError) as e:
            skipped.append(str(e))
    return out, skipped


# ---------------------------------------------------------------- the report

def broken(r):
    """trader-review's "złamany stop": a loss past -1.1R."""
    return r < review.BROKEN_STOP_R


def totals(results, n):
    """One column ("0" = the journal, "1" = replayed) in numbers."""
    usd, r = [x["usd" + n] for x in results], [x["r" + n] for x in results]
    wins, losses = [u for u in usd if u > 0], [u for u in usd if u < 0]
    kinds = [x["was" if n == "0" else "now"] for x in results]
    return {"total": sum(usd, Decimal(0)), "wins": len(wins), "losses": len(losses),
            "avg_win": review.mean(wins), "avg_loss": review.mean(losses), "avg_r": review.mean(r),
            "broken": sum(map(broken, r)), "worst": min(r), "drawdown": review.max_drawdown(usd),
            "kinds": {k: kinds.count(k) for k in ("stop", "cel", "koniec")}}


def verdict(before, after):
    """One sentence: how much of the loss came from the bot's late exits."""
    if before >= 0:
        return "obecny wynik nie jest stratą, prawdziwe zlecenia zmieniają go o %s." % review.money(after - before)
    if after >= 0:
        return "strata wynika ze spóźnionych wyjść bota: z prawdziwymi zleceniami wynik nie jest ujemny."
    if after <= before:
        return "spóźnione stopy nie tłumaczą straty. Z prawdziwymi zleceniami wynik jest podobny lub gorszy, więc strata wynika ze strategii (wejść, stopów i celów)."
    return "prawdziwe zlecenia zmniejszają stratę o %.0f%%, reszta wynika ze strategii." % float((before - after) / before * 100)


def get_spy(start, end, offline):
    try:
        path = os.path.join(offline, "SPY-daily.json") if offline else None
        return review.get_spy(start, end, path)
    except review.ReviewError:
        return None


def report(results, skipped, easy, budget, spy, title):
    """The Markdown text."""
    a, b = totals(results, "0"), totals(results, "1")
    money, n = review.money, len(results)

    def pct(x):
        return float(x / budget * 100)

    def avg(x):
        return money(x) if x is not None else "brak"
    first, last = min(x["day"] for x in results), max(x["day"] for x in results)
    diff = b["total"] - a["total"]
    L = ["# %s" % title, "",
         "Przeliczenie %d transakcji (%s do %s) tak, jakby stop i cel były prawdziwymi zleceniami: słupki 5-min z Yahoo (high/low), "
         "poślizg 0,05%%. Tylko papier, bez prowizji." % (n, first, last), "",
         "## Wynik", "",
         "| | obecny (dziennik) | przeliczony |", "| --- | --- | --- |",
         "| wynik $ | %s | **%s** |" % (money(a["total"]), money(b["total"])),
         "| wynik %% budżetu %s | %+.2f%% | **%+.2f%%** |" % (money(budget), pct(a["total"]), pct(b["total"])),
          "| średnio na transakcję $ | %s | **%s** |" % (money(a["total"] / n), money(b["total"] / n)),
         "| średnio na transakcję R | %+.2fR | **%+.2fR** |" % (a["avg_r"], b["avg_r"]),
         "| łącznie R | %+.2fR | **%+.2fR** |" % (a["avg_r"] * n, b["avg_r"] * n)]
    for label, key in (("zyskowne", "wins"), ("stratne", "losses")):
        L.append("| %s | %d (%.0f%%) | %d (%.0f%%) |" % (label, a[key], 100.0 * a[key] / n, b[key], 100.0 * b[key] / n))
    L += ["| średni zysk | %s | %s |" % (avg(a["avg_win"]), avg(b["avg_win"])),
          "| średnia strata | %s | %s |" % (avg(a["avg_loss"]), avg(b["avg_loss"])),
          "| maks. obsunięcie | %s | %s |" % (money(a["drawdown"]), money(b["drawdown"]))]
    for label, key in (("stop", "stop"), ("cel", "cel"), ("koniec sesji", "koniec")):
        L.append("| wyjścia: %s | %d | %d |" % (label, a["kinds"][key], b["kinds"][key]))
    flips = [x for x in results if x["was"] != x["now"]]
    swing = sum((abs(x["usd1"] - x["usd0"]) for x in flips), Decimal(0))
    free = sum((x["usd1"] if x["now"] != "cel" else x["usd1_free"] for x in results), Decimal(0))
    L += ["", "Różnica: **%s** na całości." % money(diff), "",
          "Wniosek: %s" % verdict(a["total"], b["total"]), "",
          "## Ile strat wynikało ze spóźnionych stopów", ""]
    late = [x for x in results if x["was"] == x["now"] == "stop"]
    extra = sum((x["usd1"] - x["usd0"] for x in late), Decimal(0))
    L += ["Bot zamknął na stopie %d transakcji. Dla %d z nich (stop także po przeliczeniu) zlecenie stop dałoby "
          "wynik lepszy o **%s** (%+.2fR)%s." % (
              a["kinds"]["stop"], len(late), money(extra), sum((x["r1"] - x["r0"] for x in late), Decimal(0)),
              ", to %.0f%% obecnej straty" % float(extra / -a["total"] * 100) if a["total"] < 0 else ""), "",
          "| | obecny | przeliczony |", "| --- | --- | --- |",
          "| strata większa niż 1,1R (miara z dziennika) | %d | **%d** |" % (a["broken"], b["broken"]),
          "| najgorsza strata | %+.2fR | %+.2fR |" % (a["worst"], b["worst"]), ""]
    gaps = sum(x["gap"] for x in results)
    slip = [x for x in results if broken(x["r1"]) and not x["gap"]]
    L += ["- Wyjścia bota na stopie po cenie niższej niż stop: %d z %d." % (
              sum(x["past0"] for x in results), a["kinds"]["stop"]),
          "- Po przeliczeniu: cena przeskoczyła stop (otwarcie słupka pod stopem): %d." % gaps,
          "- Po przeliczeniu ponad 1,1R przez sam poślizg 0,05%% (stop bardzo blisko wejścia): %d." % len(slip), "",
          "## Skąd różnica", "",
          "| grupa (obecnie → przeliczone) | transakcje | zmiana wyniku | spółki |", "| --- | --- | --- | --- |"]
    names = {"stop": "stop", "cel": "cel", "koniec": "koniec sesji"}
    for was in names:
        for now in names:
            g = [x for x in results if x["was"] == was and x["now"] == now]
            if g:
                L.append("| %s → %s | %d | %s | %s |" % (
                    names[was], names[now], len(g), money(sum((x["usd1"] - x["usd0"] for x in g), Decimal(0))),
                    ", ".join("%s (id %s)" % (x["ticker"], x["id"]) for x in g) if was != now else ""))
    L += ["", "Zmiana rodzaju wyjścia: cena dotknęła zlecenia między krokami bota i bot tego nie zauważył. "
          "Takich transakcji jest %d i przesuwają wynik łącznie o %s (w obie strony), "
          "więc kilka centów różnicy w notowaniach może zmienić sumę." % (len(flips), money(swing)), "",
          "## Porównanie z SPY", ""]
    if spy:
        s = float(spy[0])
        L += ["| | wynik | różnica do SPY |", "| --- | --- | --- |",
              "| SPY kup i trzymaj | %+.2f%% (%s) | |" % (s, money(budget * Decimal(repr(s)) / 100)),
              "| bot obecny | %+.2f%% | %+.2f pkt proc. |" % (pct(a["total"]), pct(a["total"]) - s),
              "| bot przeliczony | %+.2f%% | %+.2f pkt proc. |" % (pct(b["total"]), pct(b["total"]) - s), "",
              "SPY: zamknięcie %s do notowania %s, jak w raporcie tygodniowym." % (spy[1], spy[2])]
    else:
        L.append("Brak danych SPY.")
    L += ["", "## Wszystkie transakcje", "",
          "| id | dzień | spółka | obecnie | $ | R | przeliczone | godz. ET | $ | R |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for x in results:
        L.append("| %s | %s | %s | %s %s | %s | %+.2f | %s %s | %s | %s | %+.2f |" % (
            x["id"], x["day"], x["ticker"], names[x["was"]], x["exit0"], money(x["usd0"]), x["r0"],
            names[x["now"]], x["exit1"], x["when"].strftime("%H:%M"), money(x["usd1"]), x["r1"]))
    L += ["", "## Założenia i ograniczenia", "",
          "- Wejścia, wielkość, stop i cel bez zmian (z dziennika). Zlecenia działają od słupka 5-min, w którym bot wszedł.",
          "- Wyjścia już w słupku wejścia: %d. Ten słupek zawiera też chwilę przed wejściem, więc mogą być fałszywe." % (
              sum(x["in_entry"] for x in results)),
          "- Najpierw sprawdzany stop, potem cel. Wyjście po cenie stopu albo celu; gdy słupek otwiera się pod stopem, po cenie otwarcia. Każda sprzedaż minus 0,05%.",
          "- Gdy jeden słupek dotyka stopu i celu, liczy się stop (gorszy wariant). Takich transakcji: %d. Wariant z celem: %s." % (
              sum(x["both"] for x in results), money(totals(easy, "1")["total"])),
          "- Gdyby cel był zleceniem z limitem bez poślizgu: %s." % money(free),
          "- Bez dotknięcia zleceń zostaje prawdziwe wyjście z dziennika.",
          "- Nie policzono, że szybsze wyjście zwolniłoby miejsce na inną transakcję.",
          "- Wejścia niezgodne z danymi 5-min o ponad 0,3%%: %s." % (
              ", ".join("%s (id %s)" % (x["ticker"], x["id"]) for x in results if x["odd"]) or "brak")]
    L += ["- Pominięto: %s." % s for s in skipped] or ["- Pominięte transakcje: brak."]
    L += ["- %d transakcji w kilkunastu dniach to mała próbka." % n, "", DONE]
    return "\n".join(L) + "\n"


def build(root, limits, offline=None, name=None):
    cache = {}
    results, skipped = replay_all(root, offline, cache=cache)
    if not results:
        raise ResimError("nie udało się przeliczyć żadnej transakcji: %s" % ("; ".join(skipped) or "pusty dziennik"))
    easy, _ = replay_all(root, offline, easy=True, cache=cache)
    last = max(x["day"] for x in results)
    spy = get_spy(min(x["day"] for x in results), last, offline)
    return report(results, skipped, easy, review.read_config(limits)["budget"], spy,
                  "Przeliczenie (resim) %s" % (name or last))


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Replay the journal with the stop and the target as real orders.")
    ap.add_argument("--save", metavar="YYYY-MM-DD", help="also write journal/raport/resim-YYYY-MM-DD.md")
    ap.add_argument("--root", default=paper_bot.PROJECT, help="folder that holds journal/")
    ap.add_argument("--limits", default=os.path.join(paper_bot.HERE, "limits.json"))
    ap.add_argument("--offline", metavar="DIR", help="saved SYM-YYYY-MM-DD.json and SPY-daily.json (tests)")
    a = ap.parse_args(argv)
    try:
        if a.save:
            review.parse_date(a.save, "--save")
        text = build(a.root, a.limits, a.offline, a.save)
        if a.save:
            folder = os.path.join(a.root, "journal", "raport")
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, "resim-%s.md" % a.save), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        print(text)
        return 0
    except (ResimError, paper_bot.BotError, entry.EntryError, review.ReviewError, OSError) as e:
        print("resim.py: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
