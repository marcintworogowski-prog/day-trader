#!/usr/bin/env python3
"""Backtest: does the first hour of the session foretell the last half hour? Standard library only.

    python bot/backtest_momentum.py                      # the report, to the screen
    python bot/backtest_momentum.py --save 2026-12-10    # also journal/raport/backtest-momentum-2026-12-10.md

The rule (long only, SPY and QQQ, Yahoo 1-hour bars, the longest period Yahoo gives):
- Signal: previous session's close -> close of the 9:30-10:30 ET bar is positive.
- Buy at the close of the bar that ends at 15:30, sell at the 16:00 close.
- $1250 a trade (fractions of a share allowed), $5000 budget, 0.05% slippage each way.
- Shortened sessions are not traded; their close is still the next day's "previous close".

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
SYMBOLS = ("SPY", "QQQ")
BUDGET = 5000.0
POSITION = 1250.0
SLIP = float(paper_bot.SLIPPAGE)
YEAR = 252
T = datetime.time
FIRST, BUY, LAST, NOON_CLOSE = T(9, 30), T(14, 30), T(15, 30), T(13, 0)   # bar starts
SETTLED = T(16, 15)        # after this hour today's session counts as finished


class BacktestError(Exception):
    pass


# ---------------------------------------------------------------- data

def fetch(sym, interval, rng, offline=None):
    """Yahoo's JSON text. Offline: DIR/SYM-1h.json and DIR/SYM-1d.json."""
    if offline:
        return entry.read_text(os.path.join(offline, "%s-%s.json" % (sym, interval)))
    return entry.yahoo_get("/v8/finance/chart/%s?interval=%s&range=%s&events=div" % (
        entry.yahoo_symbol(sym), interval, rng))


def sessions(text, sym, now):
    """Yahoo 1h JSON -> [(date, {bar start: close})], oldest first, finished sessions only."""
    ch = entry.parse_chart(text, sym)
    if ch["meta"].get("dataGranularity") not in (None, "1h", "60m"):
        raise BacktestError("%s: to nie są słupki 1h" % sym)
    days = {}
    for b in ch["bars"]:
        t = entry.to_eastern(entry.utc_of(b["t"]))
        if FIRST <= t.time() < entry.CLOSE:
            days.setdefault(t.date(), {})[t.time()] = b["c"]
    out = [(d, days[d]) for d in sorted(days) if d < now.date() or (d == now.date() and now.time() >= SETTLED)]
    if len(out) < 2:
        raise BacktestError("%s: za mało danych 1h" % sym)
    return out


def daily_closes(text, sym):
    """Yahoo 1d JSON -> {date: official close}."""
    return {entry.to_eastern(entry.utc_of(b["t"])).date(): b["c"] for b in entry.parse_chart(text, sym)["bars"]}


def dividends(text):
    """{ex-date: dollars a share}."""
    ev = (json.loads(text)["chart"]["result"][0].get("events") or {}).get("dividends") or {}
    return {entry.to_eastern(entry.utc_of(x["date"])).date(): float(x["amount"]) for x in ev.values()}


def kind(bars):
    """'full', 'short' (closed at 13:00) or 'gap' (a bar the rule needs is missing)."""
    if all(t in bars for t in (FIRST, BUY, LAST)):
        return "full"
    return "short" if max(bars) <= NOON_CLOSE else "gap"


def layout(days):
    """How Yahoo cuts sessions: {("09:30", "10:30", ...): number of days}."""
    out = {}
    for _, bars in days:
        key = tuple(t.strftime("%H:%M") for t in sorted(bars))
        out[key] = out.get(key, 0) + 1
    return out


# ---------------------------------------------------------------- the rule

def pnl(buy, sell, side=1, slip=SLIP, position=POSITION, whole=False):
    """Dollars made on one trade. side -1 sells short first and buys back at the close."""
    qty = position / (buy * (1 + side * slip))
    if whole:
        qty = math.floor(qty)
    return side * qty * (sell * (1 - side * slip) - buy * (1 + side * slip))


def run(days, want=1, side=1, slip=SLIP, whole=False, official=None):
    """[(date, dollars)] for days whose signal has the sign `want`.
    `official` replaces the last bar's close (previous and own) with the daily close."""
    out = []
    for (pd, prev), (d, bars) in zip(days, days[1:]):
        if kind(bars) != "full":
            continue
        before, end = prev[max(prev)], bars[LAST]
        if official:
            before, end = official.get(pd, before), official.get(d, end)
        signal = bars[FIRST] - before
        if signal * want > 0:
            out.append((d, pnl(bars[BUY], end, side, slip, whole=whole)))
    return out


# ---------------------------------------------------------------- numbers

def sharpe(returns):
    """Yearly Sharpe of daily returns, risk-free rate 0."""
    if len(returns) < 2:
        return None
    sd = statistics.stdev(returns)
    return statistics.mean(returns) / sd * math.sqrt(YEAR) if sd > 0 else None


def drawdown(equity):
    """(dollars, percent of the peak): the deepest falls of an equity curve."""
    peak, usd, pct = equity[0], 0.0, 0.0
    for x in equity:
        peak = max(peak, x)
        usd, pct = max(usd, peak - x), max(pct, (peak - x) / peak * 100)
    return usd, pct


def stats(trades, dates, budget=BUDGET):
    """Numbers of one strategy over `dates` (a day without a trade counts as zero)."""
    by_day = dict.fromkeys(dates, 0.0)
    mine = [(d, u) for d, u in trades if d in by_day]
    for d, u in mine:
        by_day[d] += u
    equity = [budget]
    for d in dates:
        equity.append(equity[-1] + by_day[d])
    usd, n = equity[-1] - budget, len(mine)
    dd = drawdown(equity)
    return {"n": n, "win": 100.0 * sum(u > 0 for _, u in mine) / n if n else None, "usd": usd,
            "pct": usd / budget * 100, "avg": usd / n if n else None, "dd": dd[0], "dd_pct": dd[1],
            "sharpe": sharpe([b / a - 1 for a, b in zip(equity, equity[1:])])}


def hold(closes, before, dates, budget=BUDGET):
    """Buy and hold: bought at the close of `before`, valued at each close in `dates`."""
    equity = [budget * closes[d] / closes[before] for d in [before] + list(dates)]
    dd = drawdown(equity)
    return {"usd": equity[-1] - budget, "pct": (equity[-1] / budget - 1) * 100, "dd": dd[0], "dd_pct": dd[1],
            "sharpe": sharpe([b / a - 1 for a, b in zip(equity, equity[1:])])}


def anniversary(d, n):
    try:
        return d.replace(year=d.year + n)
    except ValueError:               # February 29
        return datetime.date(d.year + n, 3, 1)


def years(dates):
    """Split the dates into 12-month years counted from the first one: [[date]]."""
    out, n = [], 0
    while True:
        a, b = anniversary(dates[0], n), anniversary(dates[0], n + 1)
        part = [d for d in dates if a <= d < b]
        if part:
            out.append(part)
        if dates[-1] < b:
            return out
        n += 1


def go(parts, sharpe_bot, sharpe_spy):
    """(GO?, [reasons against]). GO: every year positive (at least two) and a Sharpe above SPY's."""
    why = []
    if len(parts) < 2:
        why.append("za mało danych na dwa lata")
    bad = [i for i, p in enumerate(parts, 1) if p["usd"] <= 0]
    if bad:
        why.append("wynik po kosztach nie jest dodatni w: %s" % ", ".join("rok %d" % i for i in bad))
    if sharpe_bot is None or sharpe_spy is None or sharpe_bot <= sharpe_spy:
        why.append("Sharpe %s nie jest lepszy niż SPY %s" % (num(sharpe_bot), num(sharpe_spy)))
    return not why, why


# ---------------------------------------------------------------- the report

def usd(x):
    return "brak" if x is None else "%s$%.2f" % ("-" if x < -0.004 else "", abs(x))


def num(x):
    return "brak" if x is None else "%.2f" % x


def pc(x):
    return "brak" if x is None else "%+.2f%%" % x


def line(label, s):
    return "| %s | %d | %s | %s | %s | %s | %s (%.2f%%) | %s |" % (
        label, s["n"], "brak" if s["win"] is None else "%.1f%%" % s["win"], usd(s["usd"]), pc(s["pct"]),
        usd(s["avg"]), usd(s["dd"]), s["dd_pct"], num(s["sharpe"]))


HEAD = ["| | transakcje | % zyskownych | wynik $ | wynik % | średnio na transakcję | maks. obsunięcie | Sharpe |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |"]


def report(data, daily, div, title):
    """The Markdown text. data: {sym: sessions}, daily: {sym: {date: close}}, div: SPY dividends."""
    all_dates = sorted(set.intersection(*(set(d for d, _ in x) for x in data.values())))
    data = {s: [x for x in days if x[0] in set(all_dates)] for s, days in data.items()}
    before, dates = all_dates[0], all_dates[1:]
    missing = [d for d in all_dates if d not in daily["SPY"]]
    if missing:
        raise BacktestError("SPY: brak dziennego zamknięcia %s" % missing[0])

    def both(**kw):
        use = kw.pop("use_official", False)
        return [t for s in data for t in run(data[s], official=daily[s] if use else None, **kw)]

    main_trades, parts = both(), years(dates)
    total = stats(main_trades, dates)
    spy = hold(daily["SPY"], before, dates)
    yearly = [stats(main_trades, p) for p in parts]
    ok, why = go(yearly, total["sharpe"], spy["sharpe"])
    gross = stats(both(slip=0.0), dates)
    names = " i ".join(data)

    L = ["# %s" % title, "",
         "Pytanie: czy dobry początek sesji (do 10:30 ET) zapowiada wzrost w ostatnich 30 minutach (15:30-16:00 ET)? "
         "%s, słupki 1h z Yahoo, %s do %s (%d sesji). Tylko papier, bot i limity bez zmian." % (
             names, dates[0], dates[-1], len(dates)), "",
         "## Werdykt: %s" % ("GO" if ok else "NO-GO"), ""]
    if ok:
        L.append("Wynik po kosztach jest dodatni w każdym roku i Sharpe (%s) jest lepszy niż SPY (%s)." % (
            num(total["sharpe"]), num(spy["sharpe"])))
    else:
        L += ["- %s%s." % (w[0].upper(), w[1:]) for w in why]
    if total["n"]:
        edge = gross["usd"] / gross["n"] / POSITION * 100
        L += ["", "Przed kosztami średnia transakcja daje %+.4f%%, a koszt to %.2f%% (poślizg przy kupnie i sprzedaży). %s" % (
            edge, SLIP * 200, "Koszt zjada cały zysk." if 0 < edge <= SLIP * 200 else
            "Przewagi nie ma nawet przed kosztami." if edge <= 0 else "")]
    L += ["", "## Wynik reguły (tylko long, po kosztach)", ""] + HEAD
    L += [line(s, stats(run(data[s]), dates)) for s in data] + [line("**razem**", total)]
    L += ["", "Wynik %% i obsunięcie liczone od budżetu %s. Pozycja %s na transakcję, najwyżej %d naraz." % (
        usd(BUDGET), usd(POSITION), len(data)),
          "", "## Porównanie z SPY kup i trzymaj", "",
          "| | wynik $ | wynik % | maks. obsunięcie | Sharpe |", "| --- | --- | --- | --- | --- |"]
    for label, s in (("reguła (razem)", total), ("SPY za cały budżet", spy)):
        L.append("| %s | %s | %s | %s (%.2f%%) | %s |" % (
            label, usd(s["usd"]), pc(s["pct"]), usd(s["dd"]), s["dd_pct"], num(s["sharpe"])))
    paid = sum(x for d, x in div.items() if before < d <= dates[-1])
    L += ["", "SPY: od zamknięcia %s do zamknięcia %s, bez dywidend. Z dywidendami (bez reinwestycji) byłoby ok. %s." % (
        before, dates[-1], pc(spy["pct"] + paid / daily["SPY"][before] * 100)),
          "", "## Wyniki osobno dla każdego roku", ""] + HEAD
    for i, (p, s) in enumerate(zip(parts, yearly), 1):
        label = "rok %d (%s do %s%s)" % (i, p[0], p[-1], ", niepełny" if p[-1] < anniversary(p[0], 1) - datetime.timedelta(days=7) else "")
        L.append(line(label, s))
        for sym in data:
            L.append(line("- w tym %s" % sym, stats(run(data[sym]), p)))
    L += ["", "| | SPY kup i trzymaj | maks. obsunięcie | Sharpe |", "| --- | --- | --- | --- |"]
    prev = before
    for i, p in enumerate(parts, 1):
        h = hold(daily["SPY"], prev, p)
        L.append("| rok %d | %s | %.2f%% | %s |" % (i, pc(h["pct"]), h["dd_pct"], num(h["sharpe"])))
        prev = p[-1]
    if len(parts) != 2:
        lit = go(yearly[:2], total["sharpe"], spy["sharpe"])[0]
        L += ["", "Yahoo dał %d sesji (730 to sesje, nie dni kalendarzowe), czyli %d lata liczone od pierwszej sesji zamiast dwóch. "
              "GO wymaga dodatniego wyniku w każdym z nich. Licząc tylko rok 1 i rok 2, werdykt byłby %s." % (
                  len(all_dates), len(parts), "taki sam" if lit == ok else "inny: %s" % ("GO" if lit else "NO-GO"))]
    L += ["", "## Wariant odwrotny (sygnał ujemny, tylko informacyjnie)", ""] + HEAD
    L += [line("kupno, gdy sygnał ujemny", stats(both(want=-1), dates)),
          line("krótka sprzedaż, gdy sygnał ujemny", stats(both(want=-1, side=-1), dates)),
          "", "Nie wpływa na werdykt.",
          "", "## Wrażliwość wyniku (razem)", ""] + HEAD
    L += [line("reguła", total), line("bez poślizgu", gross),
          line("oficjalne dzienne zamknięcie (aukcja) zamiast słupka 1h", stats(both(use_official=True), dates)),
          line("tylko całe akcje (jak w bocie)", stats(both(whole=True), dates))]
    L += ["", "## Jak Yahoo dzieli sesję na słupki 1h", ""]
    for sym in data:
        L += ["%s:" % sym, "", "| początki słupków (ET) | ile sesji |", "| --- | --- |"]
        L += ["| %s | %d |" % (", ".join(k), n) for k, n in sorted(layout(data[sym]).items(), key=lambda x: -x[1])]
        L.append("")
    full = {s: [x for x in days if kind(x[1]) == "full"] for s, days in data.items()}
    every = all(max(b) == LAST for days in full.values() for _, b in days)
    L.append("- Ostatni słupek pełnej sesji zaczyna się o 15:30 i ma tylko 30 minut (15:30-16:00 ET): **%s**." % (
        "tak, w każdej" if every else "nie w każdej"))
    L.append("- Dlatego kupno jest na zamknięciu słupka 14:30 (kończy się o 15:30), a sprzedaż na zamknięciu słupka 15:30.")
    for sym in data:
        gaps = sorted(abs(b[LAST] / daily[sym][d] - 1) * 100 for d, b in full[sym] if d in daily[sym])
        worst = max(((abs(b[LAST] / daily[sym][d] - 1) * 100, d) for d, b in full[sym] if d in daily[sym]))
        L.append("- %s: zamknięcie słupka 15:30 a oficjalne dzienne zamknięcie: różnica typowo %.3f%%, najwięcej %.2f%% (%s)." % (
            sym, statistics.median(gaps), worst[0], worst[1]))
    out = {k: sorted({d for days in data.values() for d, b in days if kind(b) == k}) for k in ("short", "gap")}
    L.append("- Pominięte dni skrócone (koniec o 13:00): %s." % (", ".join(map(str, out["short"])) or "brak"))
    L.append("- Pominięte dni z brakującym słupkiem: %s." % (", ".join(map(str, out["gap"])) or "brak"))
    lost = sorted(d for d in daily["SPY"] if before < d < dates[-1] and d not in set(all_dates))
    L.append("- Sesje, których nie ma w danych 1h: %s." % (", ".join(map(str, lost)) or "brak"))
    L += ["", "## Założenia i ograniczenia", "",
          "- Ułamki akcji dozwolone, stała pozycja (bez reinwestowania), bez prowizji i bez odsetek od gotówki.",
          "- Sharpe: dzienne zwroty od całego budżetu (dzień bez transakcji to 0), razy pierwiastek z 252, stopa wolna od ryzyka 0.",
          "- Reguła trzyma akcje 30 minut dziennie, a SPY kup i trzymaj cały czas, więc ryzyka nie da się porównać wprost.",
          "- Ceny bez korekty o dywidendy: w dniu odcięcia (4 razy w roku) sygnał jest lekko zaniżony.",
          "- Kupno i sprzedaż dokładnie na zamknięciu słupka to założenie; prawdziwe ceny mogą być gorsze.", "", DONE]
    return "\n".join(L) + "\n"


def build(now, offline=None, name=None):
    data, daily, div = {}, {}, {}
    for s in SYMBOLS:
        data[s] = sessions(fetch(s, "1h", "730d", offline), s, now)
        text = fetch(s, "1d", "5y", offline)
        daily[s] = daily_closes(text, s)
        if s == "SPY":
            div = dividends(text)
    return report(data, daily, div, "Backtest momentum %s" % (name or now.date()))


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Backtest: first hour up -> long the last half hour (SPY, QQQ).")
    ap.add_argument("--save", metavar="YYYY-MM-DD", help="also write journal/raport/backtest-momentum-YYYY-MM-DD.md")
    ap.add_argument("--root", default=paper_bot.PROJECT, help="folder that holds journal/")
    ap.add_argument("--offline", metavar="DIR", help="saved SYM-1h.json and SYM-1d.json (tests)")
    a = ap.parse_args(argv)
    try:
        if a.save:
            paper_bot.review.parse_date(a.save, "--save")
        text = build(entry.to_eastern(entry.utc_now()), a.offline, a.save)
        if a.save:
            folder = os.path.join(a.root, "journal", "raport")
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, "backtest-momentum-%s.md" % a.save), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        print(text)
        return 0
    except (BacktestError, paper_bot.BotError, entry.EntryError, paper_bot.review.ReviewError, OSError) as e:
        print("backtest_momentum.py: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
