#!/usr/bin/env python3
"""Backtest: hold SPY overnight (buy at the close, sell at the next open). Standard library only.

    python bot/backtest_overnight.py                      # the report, to the screen
    python bot/backtest_overnight.py --save 2026-12-12    # also journal/raport/backtest-overnight-2026-12-12.md

The rule (long only, SPY, Yahoo daily bars from 1993 to today):
- Buy at the close of day D, sell at the open of day D+1, every session.
- The whole account each night ($5000 at the start, fractions of a share, compounded).
- A dividend counts when the position is held into its ex-date (the open of D+1 is the ex-date).
- Cost 0.02% on the buy and on the sell (main case); 0% and 0.05% as sensitivity.
- For comparison: the session (buy at the open, sell at the close of the same day) and
  SPY buy and hold with dividends (reinvested).

It only reads Yahoo: the bot, its strategy, the limits and the journal are not touched.
"""

import argparse
import datetime
import json
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_bot  # noqa: E402

entry = paper_bot.entry
DONE = "Gotowe dla koordynatora"
SYMBOL = "SPY"
BUDGET = 5000.0
COST = 0.0002                  # main case, each way
COSTS = (0.0, 0.0002, 0.0005)  # sensitivity
YEAR = 252
START = datetime.date(1993, 1, 1)
SETTLED = datetime.time(16, 15)   # after this hour today's session counts as finished
PERIODS = (("1993-2005", 1993, 2005), ("2006-2015", 2006, 2015), ("2016-dziś", 2016, 9999))
MAIN = tuple(p[0] for p in PERIODS)   # the three periods of the verdict


class BacktestError(Exception):
    pass


# ---------------------------------------------------------------- data

def fetch(offline=None, now=None):
    """Yahoo's JSON text (daily bars and dividends since 1993). Offline: DIR/SPY-1d.json."""
    if offline:
        return entry.read_text(os.path.join(offline, "%s-1d.json" % SYMBOL))
    p1 = entry.ts_of(datetime.datetime.combine(START, datetime.time()))
    p2 = entry.ts_of(entry.utc_now()) + 86400
    return entry.yahoo_get("/v8/finance/chart/%s?period1=%d&period2=%d&interval=1d&events=div" % (SYMBOL, p1, p2))


def parse(text, now):
    """Yahoo 1d JSON -> ([(date, open, close)] oldest first, {ex-date: dollars a share}).
    Bars without an open or a close are dropped; today's session only once it is over."""
    try:
        res = json.loads(text)["chart"]["result"][0]
    except (ValueError, KeyError, TypeError, IndexError):
        raise BacktestError("Yahoo zwrócił coś nieoczekiwanego dla %s" % SYMBOL)
    if (res.get("meta") or {}).get("dataGranularity") not in (None, "1d"):
        raise BacktestError("%s: to nie są słupki dzienne" % SYMBOL)
    q = ((res.get("indicators") or {}).get("quote") or [{}])[0] or {}
    opens, closes = q.get("open") or [], q.get("close") or []
    days = {}
    for i, t in enumerate(res.get("timestamp") or []):
        o = opens[i] if i < len(opens) else None
        c = closes[i] if i < len(closes) else None
        if t is None or o is None or c is None or o <= 0 or c <= 0:
            continue
        d = entry.to_eastern(entry.utc_of(t)).date()
        if d > now.date() or (d == now.date() and now.time() < SETTLED):
            continue
        days[d] = (d, float(o), float(c))
    ev = (res.get("events") or {}).get("dividends") or {}
    div = {}
    for x in ev.values():
        d = entry.to_eastern(entry.utc_of(x["date"])).date()
        div[d] = div.get(d, 0.0) + float(x["amount"])
    out = [days[d] for d in sorted(days)]
    if len(out) < 3:
        raise BacktestError("%s: za mało danych dziennych" % SYMBOL)
    return out, div


def place_dividends(days, div):
    """{trading day: dollars}: each dividend on its ex-date, or the first session after it.
    Dividends before the first session or after the last are left out."""
    dates = [d for d, _, _ in days]
    out = {}
    for ex, amount in div.items():
        later = [d for d in dates if d >= ex]
        if ex < dates[0] or not later:
            continue
        out[later[0]] = out.get(later[0], 0.0) + amount
    return out


# ---------------------------------------------------------------- the rules: [(date, return)]

def overnight(days, div, cost=COST):
    """Buy at the close of D, sell at the open of D+1; dated D+1. The ex-date dividend is ours."""
    out = []
    for (_, _, c0), (d, o1, _) in zip(days, days[1:]):
        out.append((d, (o1 * (1 - cost) + div.get(d, 0.0)) / (c0 * (1 + cost)) - 1))
    return out


def session(days, cost=COST):
    """Buy at the open, sell at the close of the same day (from the second session, like the night)."""
    return [(d, c * (1 - cost) / (o * (1 + cost)) - 1) for d, o, c in days[1:]]


def hold(days, div):
    """Buy and hold with dividends reinvested: close to close plus the dividend."""
    return [(d, (c1 + div.get(d, 0.0)) / c0 - 1) for (_, _, c0), (d, _, c1) in zip(days, days[1:])]


# ---------------------------------------------------------------- numbers

def sharpe(returns):
    """Yearly Sharpe of daily returns, risk-free rate 0."""
    if len(returns) < 2:
        return None
    sd = statistics.stdev(returns)
    return statistics.mean(returns) / sd * math.sqrt(YEAR) if sd > 0 else None


def drawdown(equity):
    """The deepest fall of an equity curve, in percent of the peak."""
    peak, worst = equity[0], 0.0
    for x in equity:
        peak = max(peak, x)
        worst = max(worst, (peak - x) / peak * 100)
    return worst


def stats(rets, start, end, budget=BUDGET):
    """Numbers for the returns dated start..end. `start` is the close the money goes in
    (the session before the first return), which sets the length in years."""
    r = [x for d, x in rets if start < d <= end]
    if not r:
        raise BacktestError("brak danych w okresie %s do %s" % (start, end))
    equity = [budget]
    for x in r:
        equity.append(equity[-1] * (1 + x))
    growth = equity[-1] / budget
    span = (end - start).days / 365.25
    return {"n": len(r), "usd": equity[-1] - budget, "pct": (growth - 1) * 100,
            "cagr": (growth ** (1 / span) - 1) * 100 if span > 0 and growth > 0 else None,
            "dd": drawdown(equity), "sharpe": sharpe(r), "win": 100.0 * sum(x > 0 for x in r) / len(r)}


def years_back(d, n):
    try:
        return d.replace(year=d.year - n)
    except ValueError:               # February 29
        return datetime.date(d.year - n, 2, 28)


def periods(dates):
    """[(label, start, end)]: start is the session before the period's first date."""
    out = []

    def add(label, first_ok):
        inside = [i for i, d in enumerate(dates) if i > 0 and first_ok(d)]
        if inside:
            out.append((label, dates[inside[0] - 1], dates[inside[-1]]))

    for label, a, b in PERIODS:
        add(label, lambda d, a=a, b=b: a <= d.year <= b)
    last = dates[-1]
    for n in (10, 3):
        cut = years_back(last, n)
        add("ostatnie %d lat" % n if n >= 5 else "ostatnie %d lata" % n, lambda d, cut=cut: d > cut)
    return out


def verdict(night, spy):
    """(GO?, [reasons against]). night, spy: {period label: stats} after costs of 0.02%."""
    why = []
    missing = [p for p in MAIN if p not in night]
    if missing:
        why.append("brak danych dla: %s" % ", ".join(missing))
    bad = [p for p in MAIN if p in night and night[p]["pct"] <= 0]
    if bad:
        why.append("wynik po kosztach 0,02%% nie jest dodatni w: %s" % ", ".join(bad))
    key = "ostatnie 10 lat"
    a = night.get(key, {}).get("sharpe")
    b = spy.get(key, {}).get("sharpe")
    if a is None or b is None or a <= b:
        why.append("Sharpe w ostatnich 10 latach %s nie jest lepszy niż SPY kup i trzymaj %s" % (num(a), num(b)))
    return not why, why


# ---------------------------------------------------------------- the report

def usd(x):
    return "brak" if x is None else "%s$%s" % ("-" if x < -0.004 else "", "{:,.2f}".format(abs(x)))


def num(x):
    return "brak" if x is None else "%.2f" % x


def pc(x):
    return "brak" if x is None else "%+.2f%%" % x


def row(label, s):
    return "| %s | %s | %s | %s | -%.2f%% | %s | %.1f%% |" % (
        label, usd(s["usd"]), pc(s["pct"]), pc(s["cagr"]), s["dd"], num(s["sharpe"]), s["win"])


HEAD = ["| | wynik $ (z %s) | wynik całkowity | rocznie | maks. obsunięcie | Sharpe | %% zyskownych dni |" % usd(BUDGET),
        "| --- | --- | --- | --- | --- | --- | --- |"]


def cost_label(c):
    return ("%.2f%%" % (c * 100)).replace(".", ",")


def report(days, div, title):
    """The Markdown text."""
    dates = [d for d, _, _ in days]
    placed = place_dividends(days, div)
    parts = periods(dates)
    spy_r = hold(days, placed)
    night_r = {c: overnight(days, placed, c) for c in COSTS}
    sess_r = {c: session(days, c) for c in COSTS}
    night = {p: stats(night_r[COST], a, b) for p, a, b in parts}
    spy = {p: stats(spy_r, a, b) for p, a, b in parts}
    ok, why = verdict(night, spy)
    first, last = dates[0], dates[-1]
    whole = ("cały okres", first, last)

    L = ["# %s" % title, "",
         "Pytanie: czy trzymanie SPY tylko przez noc (kupno na zamknięciu, sprzedaż na otwarciu następnej sesji) "
         "daje przewagę? Dzienne notowania SPY z Yahoo, %s do %s (%d sesji, %d nocy). Tylko papier, bot i limity bez zmian." % (
             first, last, len(dates), len(dates) - 1), "",
         "## Werdykt: %s" % ("GO" if ok else "NO-GO"), ""]
    if ok:
        L.append("Wynik po kosztach 0,02%% jest dodatni we wszystkich trzech okresach, a Sharpe w ostatnich 10 latach "
                 "(%s) jest lepszy niż SPY kup i trzymaj (%s)." % (
                     num(night["ostatnie 10 lat"]["sharpe"]), num(spy["ostatnie 10 lat"]["sharpe"])))
    else:
        L += ["- %s%s." % (w[0].upper(), w[1:]) for w in why]
    g, n = stats(night_r[0.0], *whole[1:]), stats(night_r[COST], *whole[1:])
    L += ["", "Bez kosztów noc daje %s rocznie, z kosztem 0,02%% w każdą stronę %s rocznie. Koszt %s na noc "
          "(kupno i sprzedaż) przy ok. 252 nocach w roku to ok. %.1f%% rocznie." % (
              pc(g["cagr"]), pc(n["cagr"]), cost_label(2 * COST), (1 - (1 - 2 * COST) ** YEAR) * 100),
          "", "Warunki GO: wynik po kosztach 0,02%% dodatni w każdym z okresów %s oraz Sharpe w ostatnich 10 latach "
          "lepszy niż SPY kup i trzymaj." % ", ".join(MAIN)]

    L += ["", "## Wyniki (koszt 0,02% przy kupnie i sprzedaży)", ""]
    for p, a, b in [whole] + parts:
        L += ["### %s (%s do %s)" % (p, dates[dates.index(a) + 1], b), ""] + HEAD
        L += [row("noc (zamknięcie -> otwarcie)", stats(night_r[COST], a, b)),
              row("sesja (otwarcie -> zamknięcie)", stats(sess_r[COST], a, b)),
              row("SPY kup i trzymaj z dywidendami", stats(spy_r, a, b)), ""]

    L += ["## Porównanie nocy z SPY kup i trzymaj (koszt 0,02%)", "",
          "| okres | noc: rocznie | SPY: rocznie | noc: Sharpe | SPY: Sharpe | noc: obsunięcie | SPY: obsunięcie |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for p, a, b in [whole] + parts:
        x, y = stats(night_r[COST], a, b), stats(spy_r, a, b)
        L.append("| %s | %s | %s | %s | %s | -%.2f%% | -%.2f%% |" % (
            p, pc(x["cagr"]), pc(y["cagr"]), num(x["sharpe"]), num(y["sharpe"]), x["dd"], y["dd"]))

    L += ["", "## Wrażliwość na koszt (wynik całkowity / rocznie / Sharpe)", "",
          "| okres | " + " | ".join("noc %s" % cost_label(c) for c in COSTS) + " | "
          + " | ".join("sesja %s" % cost_label(c) for c in COSTS) + " |",
          "| --- |" + " --- |" * (2 * len(COSTS))]
    for p, a, b in [whole] + parts:
        cells = []
        for rets in [night_r[c] for c in COSTS] + [sess_r[c] for c in COSTS]:
            s = stats(rets, a, b)
            cells.append("%s / %s / %s" % (pc(s["pct"]), pc(s["cagr"]), num(s["sharpe"])))
        L.append("| %s | %s |" % (p, " | ".join(cells)))
    L += ["", "Koszt podany w każdą stronę (kupno i sprzedaż), czyli noc lub sesja płaci go dwa razy."]

    paid = sum(placed.values())
    same_prev = [d for (_, _, c0), (d, o1, _) in zip(days, days[1:]) if abs(o1 - c0) < 1e-9]
    same_close = [d for d, o, c in days if abs(o - c) < 1e-9]
    early = sum(d.year < 2000 for d in same_prev + same_close)
    lost = len(div) - sum(1 for x in div if first <= x <= last)
    L += ["", "## Dane", "",
          "- Yahoo: dzienne otwarcie i zamknięcie SPY (bez korekty o dywidendy) oraz dywidendy z datą odcięcia.",
          "- Dywidendy: %d wypłat w okresie, razem %s na akcję%s. Każda trafia do nocy kończącej się "
          "otwarciem w dniu odcięcia, a do SPY kup i trzymaj w tym samym dniu; sesja dywidend nie dostaje." % (
              len(placed), usd(paid), ", %d poza okresem pominięto" % lost if lost else ""),
          "- Podejrzane otwarcia: równe poprzedniemu zamknięciu %d dni, równe zamknięciu tego dnia %d dni "
          "(z tego %d przed 2000 r.), razem %.1f%% sesji. Zostają w wyniku." % (
              len(same_prev), len(same_close), early, 100.0 * len(set(same_prev + same_close)) / len(days))]
    L += ["", "## Założenia i ograniczenia", "",
          "- Cały rachunek w każdej transakcji (%s na start), ułamki akcji, zysk reinwestowany (procent składany)." % usd(BUDGET),
          "- Wynik roczny to średnioroczny wzrost (CAGR) od zamknięcia przed pierwszym dniem okresu do jego ostatniego dnia.",
          "- Noc należy do okresu według dnia sprzedaży (otwarcia). Ostatnie 10 i 3 lata liczone wstecz od %s." % last,
          "- Sharpe: dzienne zwroty, razy pierwiastek z 252, stopa wolna od ryzyka 0. Maks. obsunięcie na wartości "
          "rachunku po każdej transakcji (dla nocy: po otwarciu, więc spadki w trakcie sesji nie są widoczne).",
          "- Kupno dokładnie na zamknięciu i sprzedaż dokładnie na otwarciu (aukcje) to założenie; koszt 0,02% to "
          "przybliżenie spreadu i poślizgu. Bez prowizji, bez odsetek od gotówki w ciągu dnia, bez podatków.",
          "- Noc trzyma SPY ok. 17,5 godziny na dobę (i weekendy), ale bez handlu w sesji; SPY kup i trzymaj cały czas.",
          "", DONE]
    return "\n".join(L) + "\n"


def build(now, offline=None, name=None):
    days, div = parse(fetch(offline, now), now)
    return report(days, div, "Backtest noc (SPY) %s" % (name or now.date()))


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Backtest: SPY bought at the close and sold at the next open.")
    ap.add_argument("--save", metavar="YYYY-MM-DD", help="also write journal/raport/backtest-overnight-YYYY-MM-DD.md")
    ap.add_argument("--root", default=paper_bot.PROJECT, help="folder that holds journal/")
    ap.add_argument("--offline", metavar="DIR", help="saved SPY-1d.json (tests)")
    a = ap.parse_args(argv)
    try:
        if a.save:
            paper_bot.review.parse_date(a.save, "--save")
        text = build(entry.to_eastern(entry.utc_now()), a.offline, a.save)
        if a.save:
            folder = os.path.join(a.root, "journal", "raport")
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, "backtest-overnight-%s.md" % a.save), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        print(text)
        return 0
    except (BacktestError, paper_bot.BotError, entry.EntryError, paper_bot.review.ReviewError, OSError) as e:
        print("backtest_overnight.py: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
