#!/usr/bin/env python3
"""Backtest: "stocks in play" (5-minute opening breakout, S&P 500) against the bot's own ORB and SPY.
Standard library only.

    python bot/backtest_inplay.py                      # the report, to the screen
    python bot/backtest_inplay.py --save 2026-12-10    # also journal/raport/backtest-inplay-2026-12-10.md

In-play, per session (nothing later than the decision is used):
- RVOL = volume of the 9:30-9:35 ET bar / its mean over the 14 sessions before.
- Filters: price over $5, mean daily volume (14 sessions) over 1M, daily ATR(14) over $0.5.
- RVOL >= 2 and a rising first bar; the 4 highest RVOL get an order for the day.
- Long when a later 5-minute bar trades above the first bar's high: at that high, or at the bar's open if higher.
- Stop = entry - 10% ATR; a bar that opens under it sells at its open. A touch in the entry bar counts as the stop.
  Otherwise sold at the session's close.
- At most $50 of risk and $1250 a position, whole shares, 0.05% slippage each way.

ORB is the bot itself (paper_bot.Bot), stepped every 5 minutes in a temporary folder on the same days.

Yahoo data goes to repo/cache/<day> (not on GitHub) and is read from there on the same day.
Nothing of the bot is changed: it only reads its code, limits.json, universe.txt and the journal.
"""

import argparse
import contextlib
import datetime
import gzip
import html
import io
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.request
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_bot  # noqa: E402
import backtest_momentum as base  # noqa: E402

entry, review = paper_bot.entry, paper_bot.review
DONE = base.DONE
usd, num, pc = base.usd, base.num, base.pc
BUDGET, POSITION, RISK = 5000.0, 1250.0, 50.0
HISTORY = 14
MIN_PRICE, MIN_VOLUME, MIN_ATR = 5.0, 1e6, 0.5
RVOL, RVOL_LOW, RVOL_HIGH = 2.0, 1.5, 3.0
MAX_POSITIONS = 4
STOP_ATR = 0.10
MIN_TRADES = 100
PAUSE = 0.4
OPEN = datetime.time(9, 30)
WIKI = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"


class InplayError(Exception):
    pass


# ---------------------------------------------------------------- data

RESERVED = {"CON", "PRN", "AUX", "NUL"} | {"%s%d" % (p, i) for p in ("COM", "LPT") for i in range(1, 10)}


def file_name(name):
    """A cache file name Windows accepts: a reserved device name before the first dot
    (CON, PRN, AUX, NUL, COM1-9, LPT1-9, any case) gets a leading underscore: CON.csv -> _CON.csv."""
    stem = name.split(".")[0].rstrip(" ").upper()
    return "_" + name if stem in RESERVED else name


class Store(object):
    """Yahoo and Wikipedia pages, kept in one folder. `online` False never asks the network."""

    def __init__(self, folder, online=True, say=None):
        self.folder, self.online, self.say = folder, online, say or (lambda text: None)
        self.asked = 0

    def get(self, name, load):
        path = os.path.join(self.folder, file_name(name) + ".gz")
        if os.path.exists(path):
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                return fh.read()
        if not self.online:
            raise InplayError("brak %s w pamięci podręcznej" % name)
        if self.asked:
            time.sleep(PAUSE)
        self.asked += 1
        if self.asked % 50 == 0:
            self.say("pobrano %d plików" % self.asked)
        text = load()
        os.makedirs(self.folder, exist_ok=True)
        with gzip.open(path + ".tmp", "wt", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(path + ".tmp", path)
        return text

    def chart(self, sym, interval, rng):
        y = entry.yahoo_symbol(sym)
        text = self.get("%s-%s.json" % (y, interval), lambda: entry.yahoo_get(
            "/v8/finance/chart/%s?interval=%s&range=%s" % (y, interval, rng)))
        ch = entry.parse_chart(text, sym)
        if ch["meta"].get("dataGranularity") not in (None, interval):
            raise InplayError("%s: to nie są słupki %s" % (sym, interval))
        return ch

    def wiki(self):
        def load():
            req = urllib.request.Request(WIKI, headers={"User-Agent": entry.UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        return self.get("sp500.html", load)


def parse_sp500(text):
    """Wikipedia's page -> the symbols of the table of current members."""
    m = re.search(r'<table[^>]*id="constituents".*?</table>', text, re.S)
    out = []
    for row in re.findall(r"<tr.*?</tr>", m.group(0), re.S) if m else []:
        cell = re.search(r"<td[^>]*>(.*?)</td>", row, re.S)
        sym = html.unescape(re.sub(r"<[^>]+>", "", cell.group(1))).strip().upper() if cell else ""
        if re.fullmatch(r"[A-Z]{1,5}([.-][A-Z])?", sym):
            out.append(sym)
    return list(dict.fromkeys(out))


def sp500(store, universe):
    """(symbols, note). The bot's own list when Wikipedia does not work."""
    try:
        got = parse_sp500(store.wiki())
        if len(got) < 400:
            raise InplayError("znaleziono tylko %d spółek" % len(got))
        return got, "S&P 500 z Wikipedii (%d symboli)" % len(got)
    except (InplayError, OSError, ValueError) as e:
        return list(universe), "Wikipedia nie zadziałała (%s), użyto bot/universe.txt (%d symboli)" % (e, len(universe))


def by_day(chart, today):
    """{date: [bar]} of finished sessions: 5-minute bars of 9:30-16:00 ET, oldest first."""
    out, seen = {}, set()
    for b in sorted(chart["bars"], key=lambda b: b["t"]):
        t = entry.to_eastern(entry.utc_of(b["t"]))
        if b["t"] % 300 or not OPEN <= t.time() < entry.CLOSE or t.date() >= today or b["t"] in seen:
            continue                                   # a live tick, or not this session
        seen.add(b["t"])
        out.setdefault(t.date(), []).append(dict({k: round(b[k], 4) for k in "ohlc"}, t=b["t"], v=b["v"], et=t))
    return out


def daily_rows(chart):
    """{date: bar} of daily bars."""
    return {entry.to_eastern(entry.utc_of(b["t"])).date(): b for b in chart["bars"]}


def trading_days(spy_days):
    """(all sessions, days to trade, skipped short days). A day needs HISTORY sessions before it."""
    alldays, use, short = sorted(spy_days), [], []
    for i, d in enumerate(alldays):
        if i < HISTORY:
            continue
        hours = entry.session(d)
        (use if hours and hours[1] == entry.CLOSE else short).append(d)
    return alldays, use, short


# ---------------------------------------------------------------- in-play

def atr(rows):
    """Mean true range of rows[1:]; rows[0] only gives the first previous close."""
    tr = [max(b["h"], a["c"]) - min(b["l"], a["c"]) for a, b in zip(rows, rows[1:])]
    return sum(tr) / len(tr)


def candidates(sym, days, daily, alldays, use, reasons=None):
    """[{sym, day, rvol, atr, up, bars}] for days that pass the filters and RVOL_LOW."""
    out, pos = [], {d: i for i, d in enumerate(alldays)}
    dates = sorted(daily)
    where = {d: i for i, d in enumerate(dates)}

    def first(d):
        bars = days.get(d)
        return bars[0] if bars and bars[0]["et"].time() == OPEN else None
    for d in use:
        before = alldays[pos[d] - HISTORY:pos[d]]
        past = [first(x) for x in before]
        now, i = first(d), where.get(before[-1])
        if now is None or i is None or i < HISTORY or not all(b and b["v"] > 0 for b in past) or not now["v"]:
            if reasons is not None:
                reasons["nodata"] = reasons.get("nodata", 0) + 1
            continue
        rows = [daily[x] for x in dates[i - HISTORY:i + 1]]
        a = atr(rows)
        volume = sum(b["v"] for b in rows[1:]) / float(HISTORY)
        rvol = now["v"] / (sum(b["v"] for b in past) / float(HISTORY))
        if now["o"] > MIN_PRICE and volume > MIN_VOLUME and a > MIN_ATR and rvol >= RVOL_LOW and now["c"] > now["o"]:
            out.append({"sym": sym, "day": d, "rvol": rvol, "atr": a, "bars": days[d]})
    return out


def size(fill, stop):
    """Whole shares: at most RISK dollars to the stop and POSITION dollars in all."""
    return int(min(Decimal(str(RISK)) / (fill - stop), Decimal(str(POSITION)) / fill))


def affordable(c):
    return paper_bot.buy_fill(c["bars"][0]["h"]) <= Decimal(str(POSITION))


def trade(c, slip=True, soft=False):
    """One candidate's trade, or None when the high is never broken (or not one share fits).
    `soft`: the entry bar is a stop only if it closes at or under the stop (a touch may be before the entry)."""
    level, bars = c["bars"][0]["h"], c["bars"][1:]
    buy = paper_bot.buy_fill if slip else (lambda p: Decimal(repr(p)))
    sell = paper_bot.sell_fill if slip else (lambda p: Decimal(repr(p)))
    for i, b in enumerate(bars):
        if b["h"] > level:
            break
    else:
        return None
    price = max(level, b["o"])
    stop = round(price - STOP_ATR * c["atr"], 4)
    fill = buy(price)
    qty = size(fill, Decimal(repr(stop)))
    if qty < 1:
        return None
    why, out, when = "koniec", bars[-1]["c"], bars[-1]["et"]
    for x in bars[i:]:
        if x is not b and x["o"] <= stop:
            why, out, when = "luka", x["o"], x["et"]
            break
        if (x["c"] if soft and x is b else x["l"]) <= stop:
            why, out, when = "stop", stop, x["et"]
            break
    done = sell(out)
    money = float((done - fill) * qty)
    return {"day": c["day"], "sym": c["sym"], "rvol": c["rvol"], "at": b["et"], "entry": fill, "stop": stop, "exit": done,
            "out_at": when, "why": why, "qty": qty, "usd": money, "r": money / float((fill - Decimal(repr(stop))) * qty),
            "in_entry": why == "stop" and when == b["et"]}


def inplay(cands, min_rvol=RVOL, slip=True, first_come=False, soft=False):
    """The trades of every day. Normally only the 4 highest RVOL get an order;
    `first_come`: every candidate does, and the first 4 to break out become positions."""
    days, out = {}, []
    for c in cands:
        if c["rvol"] >= min_rvol and affordable(c):
            days.setdefault(c["day"], []).append(c)
    for d in sorted(days):
        ranked = sorted(days[d], key=lambda c: (-c["rvol"], c["sym"]))
        got = [t for t in (trade(c, slip, soft) for c in (ranked if first_come else ranked[:MAX_POSITIONS])) if t]
        out += sorted(got, key=lambda t: (t["at"], -t["rvol"]))[:MAX_POSITIONS]
    return out


# ---------------------------------------------------------------- the bot's ORB

@contextlib.contextmanager
def patched(**kw):
    old = {k: getattr(paper_bot, k) for k in kw}
    try:
        for k, v in kw.items():
            setattr(paper_bot, k, v)
        yield
    finally:
        for k, v in old.items():
            setattr(paper_bot, k, v)


def orb(charts, use, limits, universe, slippage=paper_bot.SLIPPAGE):
    """The bot itself on the days of `use`. charts: {sym: {date: [bar]}} -> [{day, sym, usd, r, why}]."""
    cfg, clock = paper_bot.read_limits(limits), {}

    def get_charts(symbols, day, today, offline):
        got = {}
        for s in symbols:
            bars = charts.get(s, {}).get(day)
            if bars:
                got[s] = {"symbol": s, "meta": {}, "prev_close": None, "data_time": None,
                          "bars": [b for b in bars if b["t"] <= clock["ts"]]}
        return got, []
    root = tempfile.mkdtemp()
    try:
        with patched(get_charts=get_charts, SLIPPAGE=slippage), contextlib.redirect_stdout(io.StringIO()):
            for d in use:
                t = datetime.datetime.combine(d, datetime.time(9, 45, 40))
                while t.hour < 16 or t.minute < 10:
                    now = entry.eastern_to_utc(t)
                    clock["ts"] = entry.ts_of(now)
                    paper_bot.Bot(root, cfg, limits, universe, now, simulated=True).step()
                    t += datetime.timedelta(minutes=5)
        path, out = os.path.join(root, "journal", "trades.csv"), []
        for r in review.load(path) if os.path.exists(path) else []:
            e, s, x, n = (review.number(r[k], "ORB") for k in ("wejscie", "stop", "wyjscie", "wielkosc"))
            money, rr = review.result(e, s, x, n)
            out.append({"day": review.parse_date(r["data"], "ORB"), "sym": r["ticker"], "usd": float(money), "r": float(rr),
                        "why": r["notatka"].rsplit(" / ", 1)[-1].strip()})
        return out
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------- numbers

def stats(trades, dates):
    """base.stats plus the mean R."""
    inside = [t for t in trades if t["day"] in set(dates)]
    s = base.stats([(t["day"], t["usd"]) for t in inside], dates, BUDGET)
    s["r"] = sum(t["r"] for t in inside) / len(inside) if inside else None
    return s


def halves(dates):
    k = (len(dates) + 1) // 2
    return dates[:k], dates[k:]


def verdict(total, first, second, orb_usd, spy_usd):
    """(GO?, [reasons against])."""
    why = []
    if total["n"] < MIN_TRADES:
        why.append("tylko %d transakcji, potrzeba co najmniej %d" % (total["n"], MIN_TRADES))
    for name, s in (("pierwszej", first), ("drugiej", second)):
        if s["usd"] <= 0:
            why.append("wynik po kosztach w %s połowie nie jest dodatni (%s)" % (name, usd(s["usd"])))
    for name, x in (("obecny ORB", orb_usd), ("SPY kup i trzymaj", spy_usd)):
        if total["usd"] <= x:
            why.append("wynik %s nie jest lepszy niż %s (%s)" % (usd(total["usd"]), name, usd(x)))
    return not why, why


# ---------------------------------------------------------------- the report

HEAD = ["| | transakcje | % zyskownych | wynik $ | wynik % | średnio $ | średnio R | maks. obsunięcie | Sharpe |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]


def line(label, s):
    return "| %s | %d | %s | %s | %s | %s | %s | %s (%.2f%%) | %s |" % (
        label, s["n"], "brak" if s["win"] is None else "%.1f%%" % s["win"], usd(s["usd"]), pc(s["pct"]), usd(s["avg"]),
        "brak" if s["r"] is None else "%+.2fR" % s["r"], usd(s["dd"]), s["dd_pct"], num(s["sharpe"]))


def spy_line(label, h):
    return "| %s | | | %s | %s | | | %s (%.2f%%) | %s |" % (
        label, usd(h["usd"]), pc(h["pct"]), usd(h["dd"]), h["dd_pct"], num(h["sharpe"]))


def report(x):
    """The Markdown text. x: the dictionary made by build()."""
    use, span, c = x["use"], x["span"], x["cands"]
    mine, theirs = inplay(c), x["orb"]
    h1, h2 = halves(use)
    s1, s2 = [d for d in span if d < h2[0]], [d for d in span if d >= h2[0]]
    spy = base.hold(x["spy"], x["before"], span, BUDGET)
    spy_h = base.hold(x["spy"], x["before"], s1, BUDGET), base.hold(x["spy"], s1[-1], s2, BUDGET)
    a, b = stats(mine, use), stats(theirs, use)
    ok, why = verdict(a, stats(mine, h1), stats(mine, h2), b["usd"], spy["usd"])
    free = stats(inplay(c, slip=False), use)
    L = ["# %s" % x["title"], "",
         "Strategia in-play (spółki z dużym wolumenem na otwarciu, wybicie szczytu pierwszego słupka 5-min) wobec obecnego "
         "ORB bota i SPY. Słupki 5-min z Yahoo, %s do %s, liczba sesji: %d. Tylko papier, bot i limity bez zmian." % (
             use[0], use[-1], len(use)), "",
         "## Werdykt: %s" % ("GO" if ok else "NO-GO"), ""]
    L += ["- %s%s." % (w[0].upper(), w[1:]) for w in why] or [
        "Co najmniej %d transakcji, zysk po kosztach w obu połowach, wynik lepszy niż ORB i SPY." % MIN_TRADES]
    L += ["", "## Wynik (po kosztach)", ""] + HEAD + [
        line("**in-play**", a), line("obecny ORB", b), spy_line("SPY kup i trzymaj", spy),
        "", "Wynik %% i obsunięcie od budżetu %s, obsunięcie na koniec dnia. SPY: od zamknięcia %s do zamknięcia %s, bez dywidend." % (
            usd(BUDGET), x["before"], span[-1]),
        "Różnica in-play do SPY: %+.2f pkt proc., do ORB: %+.2f pkt proc." % (a["pct"] - spy["pct"], a["pct"] - b["pct"]),
        "", "## Pierwsza i druga połowa okresu", ""] + HEAD
    for name, part, h in (("1. połowa (%s do %s)" % (h1[0], h1[-1]), h1, spy_h[0]),
                          ("2. połowa (%s do %s)" % (h2[0], h2[-1]), h2, spy_h[1])):
        L += [line("in-play, %s" % name, stats(mine, part)), line("ORB, %s" % name, stats(theirs, part)),
              spy_line("SPY, %s" % name, h)]
    L += ["", "## Wrażliwość", ""] + HEAD + [
        line("in-play (reguła)", a), line("in-play bez poślizgu", free),
        line("in-play RVOL ≥ 1,5", stats(inplay(c, RVOL_LOW), use)), line("in-play RVOL ≥ 3", stats(inplay(c, RVOL_HIGH), use)),
        line("in-play: zlecenia na wszystkie spółki, pierwsze 4 wybicia", stats(inplay(c, first_come=True), use)),
        line("in-play: stop w słupku wejścia tylko, gdy słupek zamknął się pod stopem (wariant łagodny)", stats(inplay(c, soft=True), use)),
        line("ORB (reguła)", b), line("ORB bez poślizgu", stats(x["orb_free"], use)),
        "", "## Jak kończyły się transakcje", "", "| | in-play | ORB |", "| --- | --- | --- |"]
    for label, key in (("stop", "stop"), ("stop z luką (po otwarciu słupka)", "luka"), ("cel", "cel"), ("koniec sesji", "koniec")):
        one = [t for t in mine if t["why"] == key]
        two = [t for t in theirs if t["why"].startswith(key)]
        L.append("| %s | %d (%s) | %d (%s) |" % (label, len(one), usd(sum(t["usd"] for t in one)), len(two), usd(sum(t["usd"] for t in two))))
    picks = [k for k in c if k["rvol"] >= RVOL and affordable(k)]
    perday = {d: sum(k["day"] == d for k in picks) for d in use}
    L += ["", "- Stop już w słupku wejścia: %d z %d transakcji in-play. Ten słupek zawiera też chwilę przed wejściem, więc część może być fałszywa (tak każe reguła)." % (
              sum(t["in_entry"] for t in mine), len(mine)),
          "- Spółek z sygnałem (RVOL ≥ 2, wzrostowy pierwszy słupek, filtry): średnio %.1f na sesję; dni bez sygnału: %d, dni z co najmniej 4: %d." % (
              len(picks) / float(len(use)), sum(v == 0 for v in perday.values()), sum(v >= 4 for v in perday.values()))]
    if mine:
        best = sorted((t["usd"] for t in mine), reverse=True)[:5]
        L.append("- 5 najlepszych transakcji in-play dało %s; bez nich wynik to %s." % (usd(sum(best)), usd(a["usd"] - sum(best))))
        L.append("- Poślizg kosztował in-play %s, czyli %s na transakcję." % (usd(free["usd"] - a["usd"]), usd((free["usd"] - a["usd"]) / a["n"])))
    L += ["", "## Sprawdzenie symulacji ORB z dziennikiem bota", "", x["check"],
          "", "## Dane", "",
          "- Lista spółek in-play: %s. Użyto %d; bez danych: %s." % (x["note"], x["used"], ", ".join(x["bad"]) or "brak"),
          "- Lista ORB: bot/universe.txt, %d z %d spółek z danymi." % (x["orb_used"], x["orb_all"]),
          "- Yahoo dał %d pełnych sesji 5-min; pierwsze %d to tylko historia do RVOL, dzisiejsza (niepełna) jest pominięta." % (x["sessions"], HISTORY),
          "- Pominięte dni skrócone: %s." % (", ".join(map(str, x["short"])) or "brak"),
          "- Pary spółka-dzień pominięte z braku historii lub wolumenu pierwszego słupka: %d z %d. Głównie dlatego, że Yahoo podaje czasem wolumen 0 dla słupka 9:30; psuje to też 14 następnych sesji spółki." % (x["nodata"], x["used"] * len(use)),
          "", "## Założenia i ograniczenia", "",
          "- Zlecenie dostają tylko 4 spółki z najwyższym RVOL; gdy któraś się nie wybije, jej miejsce zostaje puste (wariant wyżej pokazuje inną możliwość).",
          "- ATR(14) i średni wolumen: 14 sesji przed danym dniem. Cena do filtra: otwarcie pierwszego słupka. Spółki droższe niż %s odpadają." % usd(POSITION),
          "- R liczone od ceny kupna z poślizgiem do stopu, jak w dzienniku. Pozycja stała %s, także po stratach." % usd(POSITION),
          "- ORB to kod bota uruchamiany co 5 minut na zamknięciach słupków; prawdziwy bot widzi cenę ok. 40 s później.",
          "- Lista S&P 500 jest dzisiejsza, więc brak spółek, które wypadły z indeksu w tym okresie.",
          "- %d sesji to mała próbka jednego okresu na rynku." % len(use),
          "", "## Wszystkie transakcje in-play", "",
          "| dzień | spółka | RVOL | wejście ET | cena | stop | wyjście ET | cena | szt. | rodzaj | $ | R |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for t in mine:
        L.append("| %s | %s | %.1f | %s | %s | %.2f | %s | %s | %d | %s | %s | %+.2f |" % (
            t["day"], t["sym"], t["rvol"], t["at"].strftime("%H:%M"), t["entry"], t["stop"], t["out_at"].strftime("%H:%M"),
            t["exit"], t["qty"], {"koniec": "koniec sesji"}.get(t["why"], t["why"]), usd(t["usd"]), t["r"]))
    return "\n".join(L + ["", "Godziny to początek słupka 5-min.", "", DONE]) + "\n"


def journal_check(root, trades, use):
    """One sentence: the simulated ORB against the bot's real journal on the same days."""
    real = []
    path = os.path.join(root, "journal", "trades.csv")
    for r in review.load(path) if os.path.exists(path) else []:
        d = review.parse_date(r["data"], "dziennik")
        if d in set(use) and r["notatka"].startswith(paper_bot.BOT_TAG) and r["wyjscie"].strip():
            e, s, x, n = (review.number(r[k], "dziennik") for k in ("wejscie", "stop", "wyjscie", "wielkosc"))
            real.append((d, r["ticker"], float(review.result(e, s, x, n)[0])))
    if not real:
        return "Brak transakcji bota w dzienniku z tych dni."
    days = {d for d, _, _ in real}
    sim = [t for t in trades if t["day"] in days]
    both = len({(d, s) for d, s, _ in real} & {(t["day"], t["sym"]) for t in sim})
    return ("W dniach, w których bot naprawdę grał (%d dni od %s): dziennik %d transakcji i %s, symulacja %d transakcji i %s; "
            "tych samych wejść (dzień i spółka): %d." % (
                len(days), min(days), len(real), usd(sum(u for _, _, u in real)), len(sim), usd(sum(t["usd"] for t in sim)), both))


def build(root, store, today, title):
    universe = paper_bot.read_universe(os.path.join(paper_bot.HERE, "universe.txt"))
    limits = os.path.join(paper_bot.HERE, "limits.json")
    spy_days = by_day(store.chart("SPY", "5m", "60d"), today)
    spy = {d: b["c"] for d, b in daily_rows(store.chart("SPY", "1d", "1y")).items()}
    alldays, use, short = trading_days(spy_days)
    if len(use) < 2:
        raise InplayError("za mało sesji 5-min: %d" % len(alldays))
    before = alldays[alldays.index(use[0]) - 1]
    span = [d for d in alldays if use[0] <= d <= use[-1]]
    if [d for d in [before] + span if d not in spy]:
        raise InplayError("SPY: brak dziennego zamknięcia")
    symbols, note = sp500(store, universe)
    cands, bad, charts, reasons, used, errors = [], [], {}, {}, 0, 0
    for sym in list(dict.fromkeys(symbols + universe)):
        try:
            days = by_day(store.chart(sym, "5m", "60d"), today)
            errors = 0
            if sym in universe:
                charts[sym] = {d: days[d] for d in use if d in days}
            if sym in symbols:
                daily = daily_rows(store.chart(sym, "1d", "1y"))
                cands += candidates(sym, days, daily, alldays, use, reasons)
                used += 1
        except (entry.EntryError, InplayError, OSError) as e:
            store.say("%s: %s" % (sym, e))
            bad.append(sym)
            errors += 1
            if errors >= 10:
                raise InplayError("10 błędów danych z rzędu, ostatni: %s" % e)
    store.say("dane gotowe, liczę ORB")
    trades = orb(charts, use, limits, universe)
    return report({"title": title, "use": use, "span": span, "before": before, "spy": spy, "cands": cands, "note": note,
                   "orb": trades, "orb_free": orb(charts, use, limits, universe, Decimal(0)), "bad": bad, "used": used,
                   "orb_used": len(charts), "orb_all": len(universe), "sessions": len(alldays), "short": short,
                   "nodata": reasons.get("nodata", 0), "check": journal_check(root, trades, use)})


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Backtest: stocks in play against the bot's ORB and SPY.")
    ap.add_argument("--save", metavar="YYYY-MM-DD", help="also write journal/raport/backtest-inplay-YYYY-MM-DD.md")
    ap.add_argument("--root", default=paper_bot.PROJECT, help="folder that holds journal/")
    ap.add_argument("--day", metavar="YYYY-MM-DD", help="use only the data saved on this day (no network)")
    ap.add_argument("--cache", default=os.path.join(paper_bot.PROJECT, "repo", "cache"))
    a = ap.parse_args(argv)
    try:
        today = entry.to_eastern(entry.utc_now()).date()
        if a.save:
            review.parse_date(a.save, "--save")
        if a.day:
            today = review.parse_date(a.day, "--day")
        store = Store(os.path.join(a.cache, today.isoformat()), not a.day, lambda text: print(text, file=sys.stderr, flush=True))
        text = build(a.root, store, today, "Backtest in-play %s" % (a.save or today))
        if a.save:
            folder = os.path.join(a.root, "journal", "raport")
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, "backtest-inplay-%s.md" % a.save), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        print(text)
        return 0
    except (InplayError, paper_bot.BotError, entry.EntryError, review.ReviewError, OSError) as e:
        print("backtest_inplay.py: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
