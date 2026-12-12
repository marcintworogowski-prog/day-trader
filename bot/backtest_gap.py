#!/usr/bin/env python3
"""Backtest: gap up on heavy volume, held up to 10 sessions (S&P 500, 400 and 600). Standard library only.

    python bot/backtest_gap.py                      # the report, to the screen
    python bot/backtest_gap.py --save 2026-12-12    # also journal/raport/backtest-gap-2026-12-12.md
    python bot/backtest_gap.py --offline --save 2026-12-12   # only repo/cache/gap-2026-12-12, no network

The rule (long only, Yahoo daily bars from 2000):
- Liquid on day D: close over $5 and mean turnover (close x volume) of the 50 sessions before over $5M.
- Signal on D: open at least 4% over the close of D-1, volume at least 3x the mean of the 50 sessions
  before, close at or above the middle of the day's range.
- Buy at the close of D. Stop = the low of D: from D+1 a low at or under it sells at the stop,
  an open under it (a gap down) sells at the open. Otherwise sold at the close of D+10.
- At most 4 positions at once; with more signals, the highest volume / mean volume first.
- $1250 a position (whole shares), $5000 budget, cost each way: large 0.05%, mid 0.10%, small 0.20%.

Data goes to repo/cache/gap-<day> (not on GitHub) and is read from there on the same day.
Each Yahoo request: 20 s timeout, at most 3 tries with longer pauses; then the stock is skipped
and listed as missing in the report. --offline reads the newest gap-<day> folder (or --day) only.
Nothing of the bot is changed: it only reads Yahoo and Wikipedia.
"""

import argparse
import bisect
import datetime
import json
import math
import os
import statistics
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_bot  # noqa: E402
import backtest_inplay as inplay  # noqa: E402

entry = paper_bot.entry
DONE = "Gotowe dla koordynatora"
BUDGET, POSITION, MAX_POSITIONS = 5000.0, 1250.0, 4
LOOKBACK, GAP, VOL_X = 50, 0.04, 3.0
MIN_PRICE, MIN_TURNOVER = 5.0, 5e6
HOLD, HOLDS = 10, (5, 10, 20)
MIN_TRADES = 300
YEAR = 252
START = datetime.date(2000, 1, 1)
SETTLED = datetime.time(16, 15)
WIKI = "https://en.wikipedia.org/wiki/List_of_S%%26P_%s_companies"
# (group, index, cost each way); a symbol on two lists keeps the first group
GROUPS = (("duże", "500", 0.0005), ("średnie", "400", 0.0010), ("małe", "600", 0.0020))
COST = {g: c for g, _, c in GROUPS}
PERIODS = (("2000-2009", 2000, 2009), ("2010-2018", 2010, 2018), ("2019-dziś", 2019, 9999))
MAIN = tuple(p[0] for p in PERIODS)
TEN = "ostatnie 10 lat"
TIMEOUT = 20                 # seconds for one Yahoo request
TRIES = 3
RETRY_PAUSE = (5, 15)        # seconds before the 2nd and the 3rd try


class GapError(Exception):
    pass


def _sleep(seconds):
    time.sleep(seconds)


def yahoo_fetch(path, opener=None, sleep=None):
    """GET a Yahoo path: at most TRIES tries, TIMEOUT seconds each, longer pauses in between,
    query2 and query1 in turn. An HTTP 404 is an answer (an unknown ticker). After the last
    failed try: GapError."""
    opener = opener or entry._open_url
    sleep = sleep or _sleep
    last = "brak odpowiedzi"
    for k in range(TRIES):
        if k:
            sleep(RETRY_PAUSE[min(k - 1, len(RETRY_PAUSE) - 1)])
        url = "https://%s.finance.yahoo.com%s" % (entry.HOSTS[k % len(entry.HOSTS)], path)
        try:
            return opener(url, timeout=TIMEOUT)
        except urllib.error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", "replace") if e.code == 404 else None
            except Exception:
                body = None
            finally:
                e.close()
            if body:
                return body
            last = "HTTP %d" % e.code
        except (OSError, ValueError) as e:      # URLError, timeouts and broken answers
            last = "%s" % (getattr(e, "reason", None) or e)
    raise GapError("Yahoo nie odpowiedział po %d próbach (%s)" % (TRIES, last))


# ---------------------------------------------------------------- data

def parse_daily(text, now, sym="?"):
    """Yahoo 1d JSON -> (rows, splits, dividends). rows: [(date, o, h, l, c, v)] oldest first,
    prices adjusted for splits (as Yahoo gives them); splits: [(date, ratio)]; dividends: {date: $}.
    Rows without a price are dropped; today's session only once it is over."""
    try:
        res = json.loads(text)["chart"]["result"]
    except (ValueError, KeyError, TypeError):
        raise GapError("%s: Yahoo zwrócił coś nieoczekiwanego" % sym)
    if not res:
        return [], [], {}
    res = res[0] or {}
    if (res.get("meta") or {}).get("dataGranularity") not in (None, "1d"):
        raise GapError("%s: to nie są słupki dzienne" % sym)
    q = ((res.get("indicators") or {}).get("quote") or [{}])[0] or {}

    def col(k, i):
        arr = q.get(k) or []
        return arr[i] if i < len(arr) else None
    days = {}
    for i, t in enumerate(res.get("timestamp") or []):
        bar = [col(k, i) for k in ("open", "high", "low", "close")]
        if t is None or any(x is None or x <= 0 for x in bar):
            continue
        d = entry.to_eastern(entry.utc_of(t)).date()
        if d > now.date() or (d == now.date() and now.time() < SETTLED):
            continue
        o, h, lo, c = (float(x) for x in bar)
        days[d] = (d, o, max(h, o, c), min(lo, o, c), c, float(col("volume", i) or 0))
    ev = res.get("events") or {}
    splits = []
    for x in (ev.get("splits") or {}).values():
        try:
            ratio = float(x["numerator"]) / float(x["denominator"])
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            continue
        if ratio > 0:
            splits.append((entry.to_eastern(entry.utc_of(x["date"])).date(), ratio))
    div = {}
    for x in (ev.get("dividends") or {}).values():
        d = entry.to_eastern(entry.utc_of(x["date"])).date()
        div[d] = div.get(d, 0.0) + float(x["amount"])
    return [days[d] for d in sorted(days)], sorted(splits), div


def encode(rows, splits, div):
    """A compact text for the cache."""
    L = ["#split,%s,%r" % (d, r) for d, r in splits] + ["#div,%s,%r" % (d, a) for d, a in sorted(div.items())]
    L += ["%s,%r,%r,%r,%r,%r" % r for r in rows]
    return "\n".join(L or ["#none"]) + "\n"


def decode(text):
    rows, splits, div = [], [], {}
    for line in text.splitlines():
        if not line or line == "#none":
            continue
        p = line.split(",")
        if p[0] == "#split":
            splits.append((datetime.date.fromisoformat(p[1]), float(p[2])))
        elif p[0] == "#div":
            div[datetime.date.fromisoformat(p[1])] = float(p[2])
        else:
            rows.append((datetime.date.fromisoformat(p[0]),) + tuple(float(x) for x in p[1:6]))
    return rows, splits, div


def factors(rows, splits):
    """Per row: how many of today's shares one share of that day was (raw price = Yahoo price x factor)."""
    out, f, j = [1.0] * len(rows), 1.0, len(splits) - 1
    for i in range(len(rows) - 1, -1, -1):
        while j >= 0 and splits[j][0] > rows[i][0]:
            f *= splits[j][1]
            j -= 1
        out[i] = f
    return out


class Data(object):
    """Wikipedia lists and Yahoo daily bars through a cache folder (inplay.Store)."""

    def __init__(self, store, now):
        self.store, self.now = store, now

    def wiki(self, index):
        def load():
            req = urllib.request.Request(WIKI % index, headers={"User-Agent": entry.UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        return self.store.get("sp%s.html" % index, load)

    def daily(self, sym):
        y = entry.yahoo_symbol(sym)
        p1 = entry.ts_of(datetime.datetime.combine(START, datetime.time()))
        p2 = entry.ts_of(entry.utc_now()) + 86400

        def load():
            text = yahoo_fetch("/v8/finance/chart/%s?period1=%d&period2=%d&interval=1d&events=div%%7Csplit" % (y, p1, p2))
            return encode(*parse_daily(text, self.now, sym))
        return decode(self.store.get("%s.csv" % y, load))


def universe(data):
    """([(symbol, group)], notes). Each list must give a sensible number of symbols."""
    out, seen, notes = [], {}, []
    for group, index, _ in GROUPS:
        syms = inplay.parse_sp500(data.wiki(index))
        if len(syms) < 300:
            raise GapError("S&P %s: z Wikipedii tylko %d symboli" % (index, len(syms)))
        twice = [s for s in syms if s in seen]
        notes.append("S&P %s (%s): %d symboli%s" % (index, group, len(syms), "" if not twice else
                     ", %d już na wcześniejszej liście (zostają w grupie %s): %s" % (
                         len(twice), "/".join(sorted({seen[s] for s in twice})), ", ".join(twice))))
        for s in syms:
            if s not in seen:
                seen[s] = group
                out.append((s, group))
    return out, notes


# ---------------------------------------------------------------- signals and trades

def signals(sym, group, rows, splits):
    """Candidates [{sym, group, date, ratio, entry, stop, raw, factor, after}] of one stock.
    `after` holds the rows of the next max(HOLDS) sessions (fewer at the end of the data)."""
    out, f = [], factors(rows, splits)
    vol = [r[5] for r in rows]
    turn = [r[4] * r[5] for r in rows]          # split-adjusted close x volume = the real dollars
    sv, st = sum(vol[:LOOKBACK]), sum(turn[:LOOKBACK])
    for i in range(LOOKBACK, len(rows)):
        d, o, h, lo, c, v = rows[i]
        mean_v, mean_t = sv / LOOKBACK, st / LOOKBACK
        sv += vol[i] - vol[i - LOOKBACK]
        st += turn[i] - turn[i - LOOKBACK]
        raw = c * f[i]
        if raw <= MIN_PRICE or mean_t <= MIN_TURNOVER or mean_v <= 0:
            continue
        if o >= rows[i - 1][4] * (1 + GAP) and v >= VOL_X * mean_v and c >= (h + lo) / 2 and lo < c:
            out.append({"sym": sym, "group": group, "date": d, "ratio": v / mean_v, "entry": c, "stop": lo,
                        "raw": raw, "factor": f[i], "after": rows[i + 1:i + 1 + max(HOLDS)]})
    return out


def outcome(c, hold=HOLD):
    """(exit date, price, why, [(date, close) held before the exit day]) or None when the data ends first."""
    path = []
    for k, (d, o, h, lo, cl, v) in enumerate(c["after"][:hold], 1):
        if o <= c["stop"]:
            return d, o, "luka pod stop", path
        if lo <= c["stop"]:
            return d, c["stop"], "stop", path
        if k == hold:
            return d, cl, "zamknięcie D+%d" % hold, path
        path.append((d, cl))
    return None


def trade(c, hold=HOLD, cost_x=1.0):
    """One trade in dollars, or None (no full data, or $1250 does not buy one share)."""
    out = outcome(c, hold)
    cost = COST[c["group"]] * cost_x
    shares = int(POSITION // (c["raw"] * (1 + cost)))
    if out is None or shares < 1:
        return None
    d, px, why, path = out
    units = shares * c["factor"]                 # the same holding in Yahoo's (adjusted) units
    buy, sell = c["entry"] * (1 + cost), px * (1 - cost)
    steps, prev = [(c["date"], units * (c["entry"] - buy))], c["entry"]
    for day, close in path:
        steps.append((day, units * (close - prev)))
        prev = close
    steps.append((d, units * (sell - prev)))
    pnl = units * (sell - buy)
    return {"sym": c["sym"], "group": c["group"], "date": c["date"], "exit": d, "why": why, "shares": shares,
            "usd": pnl, "pct": (sell / buy - 1) * 100, "r": pnl / (units * (c["entry"] - c["stop"])), "steps": steps}


def simulate(cands, hold=HOLD, cost_x=1.0):
    """(trades, counts): at most MAX_POSITIONS at once, the highest ratio first, one position a stock.
    A position frees its place on its exit day, before that day's close."""
    by_day = {}
    for c in cands:
        by_day.setdefault(c["date"], []).append(c)
    trades, held = [], []
    counts = {"sygnały": len(cands), "brak miejsca": 0, "spółka już w portfelu": 0,
              "dane kończą się przed wyjściem": 0, "1250 $ nie starcza na 1 akcję": 0}
    for d in sorted(by_day):
        held = [t for t in held if t["exit"] > d]
        for c in sorted(by_day[d], key=lambda x: (-x["ratio"], x["sym"])):
            if len(held) >= MAX_POSITIONS:
                counts["brak miejsca"] += 1
                continue
            if any(t["sym"] == c["sym"] for t in held):
                counts["spółka już w portfelu"] += 1
                continue
            t = trade(c, hold, cost_x)
            if t is None:
                counts["dane kończą się przed wyjściem" if outcome(c, hold) is None else "1250 $ nie starcza na 1 akcję"] += 1
                continue
            held.append(t)
            trades.append(t)
    return trades, counts


# ---------------------------------------------------------------- numbers

def sharpe(returns):
    if len(returns) < 2:
        return None
    sd = statistics.stdev(returns)
    return statistics.mean(returns) / sd * math.sqrt(YEAR) if sd > 0 else None


def drawdown(equity):
    peak, worst = equity[0], 0.0
    for x in equity:
        peak = max(peak, x)
        worst = max(worst, (peak - x) / peak * 100)
    return worst


def daily_pnl(trades, calendar):
    """{session: dollars} marked to market at each close; a day off the calendar goes to the next session."""
    out = {}
    for t in trades:
        for d, x in t["steps"]:
            i = bisect.bisect_left(calendar, d)
            if i < len(calendar):
                out[calendar[i]] = out.get(calendar[i], 0.0) + x
    return out


def curve_stats(pnl, calendar, start, end):
    """$ result, yearly %, drawdown and Sharpe of a fixed $5000 account over the sessions start < d <= end."""
    equity = [BUDGET]
    for d in calendar[bisect.bisect_right(calendar, start):bisect.bisect_right(calendar, end)]:
        equity.append(equity[-1] + pnl.get(d, 0.0))
    growth, span = equity[-1] / BUDGET, (end - start).days / 365.25
    return {"usd": equity[-1] - BUDGET, "cagr": (growth ** (1 / span) - 1) * 100 if span > 0 and growth > 0 else None,
            "dd": drawdown(equity), "sharpe": sharpe([b / a - 1 for a, b in zip(equity, equity[1:]) if a > 0])}


def stats(trades, calendar, start, end):
    """Trades counted by entry day in start < d <= end; dollars marked to market in the same sessions."""
    mine = [t for t in trades if start < t["date"] <= end]
    s = curve_stats(daily_pnl(trades, calendar), calendar, start, end)
    n = len(mine)
    s.update({"n": n, "win": 100.0 * sum(t["usd"] > 0 for t in mine) / n if n else None,
              "pct": statistics.mean(t["pct"] for t in mine) if n else None,
              "r": statistics.mean(t["r"] for t in mine) if n else None})
    return s


def hold_spy(rows, div, start, end):
    """SPY buy and hold with dividends reinvested (close to close plus the ex-date dividend)."""
    closes = {r[0]: r[4] for r in rows}
    cal = sorted(closes)
    pnl, eq = {}, BUDGET
    for a, b in zip(cal, cal[1:]):
        if start < b <= end:
            r = (closes[b] + div.get(b, 0.0)) / closes[a] - 1
            pnl[b] = eq * r
            eq += pnl[b]
    equity = [BUDGET]
    for d in cal:
        if start < d <= end:
            equity.append(equity[-1] + pnl[d])
    growth, span = equity[-1] / BUDGET, (end - start).days / 365.25
    return {"usd": equity[-1] - BUDGET, "cagr": (growth ** (1 / span) - 1) * 100 if span > 0 else None,
            "dd": drawdown(equity), "sharpe": sharpe([b / a - 1 for a, b in zip(equity, equity[1:])])}


def years_back(d, n):
    try:
        return d.replace(year=d.year - n)
    except ValueError:
        return datetime.date(d.year - n, 2, 28)


def periods(calendar):
    """[(label, start, end)]: start is the session before the first one of the period."""
    out = []

    def add(label, ok):
        inside = [i for i, d in enumerate(calendar) if i > 0 and ok(d)]
        if inside:
            out.append((label, calendar[inside[0] - 1], calendar[inside[-1]]))
    for label, a, b in PERIODS:
        add(label, lambda d, a=a, b=b: a <= d.year <= b)
    cut = years_back(calendar[-1], 10)
    add(TEN, lambda d: d > cut)
    return out


def verdict(n, parts, spy):
    """(GO?, [reasons against]). parts, spy: {period: stats}."""
    why = []
    if n < MIN_TRADES:
        why.append("tylko %d transakcji (potrzeba co najmniej %d)" % (n, MIN_TRADES))
    missing = [p for p in MAIN if p not in parts]
    if missing:
        why.append("brak danych dla: %s" % ", ".join(missing))
    bad = [p for p in MAIN if p in parts and parts[p]["usd"] <= 0]
    if bad:
        why.append("wynik po kosztach nie jest dodatni w: %s" % ", ".join(bad))
    a, b = parts.get(TEN, {}).get("sharpe"), spy.get(TEN, {}).get("sharpe")
    if a is None or b is None or a <= b:
        why.append("Sharpe w ostatnich 10 latach %s nie jest lepszy niż SPY %s" % (num(a), num(b)))
    return not why, why


# ---------------------------------------------------------------- the report

def usd(x):
    return "brak" if x is None else "%s$%s" % ("-" if x < -0.004 else "", "{:,.2f}".format(abs(x)))


def num(x):
    return "brak" if x is None else "%.2f" % x


def pc(x, digits=2):
    return "brak" if x is None else "%+.*f%%" % (digits, x)


HEAD = ["| | transakcje | % zyskownych | średnio % | średnio R | wynik $ | rocznie | maks. obsunięcie | Sharpe |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]


def row(label, s):
    return "| %s | %d | %s | %s | %s | %s | %s | -%.2f%% | %s |" % (
        label, s["n"], "brak" if s["win"] is None else "%.1f%%" % s["win"], pc(s["pct"]),
        "brak" if s["r"] is None else "%+.2f" % s["r"], usd(s["usd"]), pc(s["cagr"]), s["dd"], num(s["sharpe"]))


def spy_row(s):
    return "| SPY kup i trzymaj (dywidendy) | | | | | %s | %s | -%.2f%% | %s |" % (
        usd(s["usd"]), pc(s["cagr"]), s["dd"], num(s["sharpe"]))


def report(cands, spy_rows, spy_div, notes, title, data_lines=()):
    calendar = [r[0] for r in spy_rows if r[0] >= START]
    if len(calendar) < LOOKBACK + 2:
        raise GapError("SPY: za mało danych")
    trades, counts = simulate(cands)
    parts = periods(calendar)
    whole = ("cały okres", calendar[0], calendar[-1])
    groups = [g for g, _, _ in GROUPS]
    total = {p: stats(trades, calendar, a, b) for p, a, b in parts}
    spy = {p: hold_spy(spy_rows, spy_div, a, b) for p, a, b in parts}
    n_all = len(trades)
    ok, why = verdict(n_all, total, spy)

    L = ["# %s" % title, "",
         "Pytanie: czy luka w górę (otwarcie co najmniej 4%% nad poprzednim zamknięciem) na dużym wolumenie, "
         "z zamknięciem w górnej połowie dnia, daje przewagę w ciągu następnych %d sesji? Spółki z dzisiejszych list "
         "S&P 500, S&P 400 i S&P 600, dzienne notowania z Yahoo, %s do %s. Tylko papier, bot i limity bez zmian." % (
             HOLD, calendar[0], calendar[-1]), "",
         "## Werdykt: %s" % ("GO" if ok else "NO-GO"), ""]
    if ok:
        L.append("Co najmniej %d transakcji, wynik po kosztach dodatni w okresach %s i Sharpe w ostatnich 10 latach "
                 "(%s) lepszy niż SPY (%s)." % (MIN_TRADES, ", ".join(MAIN), num(total[TEN]["sharpe"]), num(spy[TEN]["sharpe"])))
    else:
        L += ["- %s%s." % (w[0].upper(), w[1:]) for w in why]
    L += ["", "Warunki GO: łącznie co najmniej %d transakcji, wynik po kosztach dodatni w każdym z okresów %s "
          "i Sharpe w ostatnich 10 latach lepszy niż SPY kup i trzymaj z dywidendami." % (MIN_TRADES, ", ".join(MAIN)),
          "", "**Uwaga: błąd przeżywalności.** Listy spółek są dzisiejsze. Spółki, które w latach 2000-2026 zbankrutowały, "
          "zostały przejęte albo wypadły z indeksów, nie są w teście, a te, które dziś są w indeksach, w przeszłości "
          "zwykle rosły. To zawyża wynik, najbardziej we wczesnych latach i w grupie małych spółek."]

    L += ["", "## Wyniki (po kosztach)", ""]
    for p, a, b in [whole] + parts:
        L += ["### %s (%s do %s)" % (p, calendar[calendar.index(a) + 1], b), ""] + HEAD
        L.append(row("**łącznie**", stats(trades, calendar, a, b)))
        for g in groups:
            L.append(row(g, stats([t for t in trades if t["group"] == g], calendar, a, b)))
        L += [spy_row(hold_spy(spy_rows, spy_div, a, b)), ""]
    L += ["Wynik $, rocznie, obsunięcie i Sharpe: wartość rachunku %s na zamknięciu każdej sesji (bez reinwestowania). "
          "Wiersz grupy to tylko jej transakcje z tego samego portfela (te same 4 miejsca). Transakcja należy do okresu "
          "według dnia wejścia; dolary według dnia, w którym powstały." % usd(BUDGET)]

    L += ["", "## Porównanie z SPY kup i trzymaj (z dywidendami)", "",
          "| okres | reguła: rocznie | SPY: rocznie | reguła: Sharpe | SPY: Sharpe | reguła: obsunięcie | SPY: obsunięcie |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for p, a, b in [whole] + parts:
        x, y = stats(trades, calendar, a, b), hold_spy(spy_rows, spy_div, a, b)
        L.append("| %s | %s | %s | %s | %s | -%.2f%% | -%.2f%% |" % (
            p, pc(x["cagr"]), pc(y["cagr"]), num(x["sharpe"]), num(y["sharpe"]), x["dd"], y["dd"]))

    exits = {}
    for t in trades:
        exits[t["why"]] = exits.get(t["why"], 0) + 1
    L += ["", "## Sygnały i wyjścia", "", "| | liczba |", "| --- | --- |"]
    L += ["| %s | %d |" % (k, v) for k, v in counts.items()]
    L += ["| transakcje | %d |" % n_all]
    L += ["| - wyjście: %s | %d |" % (k, v) for k, v in sorted(exits.items(), key=lambda x: -x[1])]
    L += ["| - w tym grupa %s | %d |" % (g, sum(t["group"] == g for t in trades)) for g in groups]

    L += ["", "## Wrażliwość (tylko informacyjnie, nie wpływa na werdykt)", "",
          "Każda komórka: transakcje / wynik $ / rocznie / Sharpe.", "",
          "| okres | główny wariant | koszty x0 | koszty x2 | wyjście po 5 sesjach | wyjście po 20 sesjach |",
          "| --- | --- | --- | --- | --- | --- |"]
    variants = [trades] + [simulate(cands, h, x)[0] for h, x in ((HOLD, 0.0), (HOLD, 2.0), (5, 1.0), (20, 1.0))]
    for p, a, b in [whole] + parts:
        cells = []
        for v in variants:
            s = stats(v, calendar, a, b)
            cells.append("%d / %s / %s / %s" % (s["n"], usd(s["usd"]), pc(s["cagr"]), num(s["sharpe"])))
        L.append("| %s | %s |" % (p, " | ".join(cells)))

    L += ["", "## Dane", ""] + list(data_lines) + ([""] if data_lines else []) + ["- %s." % x for x in notes]
    L += ["", "## Założenia i ograniczenia", "",
          "- Filtr ceny (> 5 $) i wielkość pozycji liczone na cenie z dnia transakcji (Yahoo podaje ceny po splitach; "
          "cofnięto je o splity). Obrót i wolumen względny nie zależą od splitów.",
          "- Średnie z 50 sesji przed dniem D (bez dnia D). Sygnał i wejście na zamknięciu D to założenie, że zlecenie "
          "trafia na aukcję zamknięcia; w praktyce trzeba je złożyć przed 15:50 ET, gdy wolumen dnia nie jest jeszcze pełny.",
          "- Stop sprawdzany na dziennym minimum: przy otwarciu pod stopem wyjście po otwarciu, inaczej dokładnie po stopie "
          "(bez poślizgu ponad koszt). Gdy w jednym dniu cena dotknie stopu, nie wiadomo, co było pierwsze; stop ma pierwszeństwo.",
          "- Koszt na stronę: duże 0,05%%, średnie 0,10%%, małe 0,20%% (spread i poślizg), bez prowizji i podatków, "
          "gotówka bez odsetek. Całe akcje, najwyżej %s na pozycję, najwyżej %d naraz, jedna pozycja na spółkę." % (
              usd(POSITION), MAX_POSITIONS),
          "- Ceny Yahoo bez korekty o dywidendy; dywidendy w trakcie transakcji nie są doliczane. SPY kup i trzymaj z dywidendami (reinwestowanymi).",
          "- Sharpe: dzienne zwroty rachunku, razy pierwiastek z 252, stopa wolna od ryzyka 0.",
          "", DONE]
    return "\n".join(L) + "\n"


def data_section(uni, used, empty, missing):
    """The "Dane" lines: per group how many stocks were used and how many are missing."""
    L = ["| grupa | na liście | użyte | za mało danych w Yahoo | brakuje (nie pobrano) |",
         "| --- | --- | --- | --- | --- |"]
    for g, _, _ in GROUPS:
        mine = [s for s, x in uni if x == g]
        L.append("| %s | %d | %d | %d | %d |" % (g, len(mine), sum(s in used for s in mine),
                                               sum(s in empty for s in mine), sum(s in missing for s in mine)))
    L.append("| **razem** | %d | %d | %d | %d |" % (len(uni), len(used), len(empty), len(missing)))
    L += ["", "Za mało danych w Yahoo (do %d sesji od 2000 r. albo brak notowań): %s." % (
        LOOKBACK, ", ".join(sorted(empty)) or "brak"),
          "", "Brakujące spółki (po %d nieudanych próbach albo bez pliku w pamięci podręcznej): %s." % (
              TRIES, ", ".join("%s (%s)" % (s, missing[s]) for s in sorted(missing)) or "brak")]
    return L


def build(data, say=None, label=None):
    say = say or (lambda text: None)
    uni, notes = universe(data)
    spy_rows, _, spy_div = data.daily("SPY")
    cands, used, empty, missing = [], set(), set(), {}
    for i, (sym, group) in enumerate(uni, 1):
        if i % 100 == 0:
            say("spółki: %d z %d" % (i, len(uni)))
        try:
            rows, splits, _ = data.daily(sym)
        except (entry.EntryError, GapError, inplay.InplayError, OSError) as e:
            missing[sym] = str(e)
            say("pominięto %s: %s" % (sym, e))
            continue
        rows = [r for r in rows if r[0] >= START]
        if len(rows) <= LOOKBACK:
            empty.add(sym)
            continue
        used.add(sym)
        cands += signals(sym, group, rows, splits)
    notes = notes + ["Dane: Yahoo (dzienne open, high, low, close, volume, splity, dywidendy SPY), "
                     "listy z Wikipedii z dnia pobrania; pamięć podręczna w repo/cache"]
    return report(cands, spy_rows, spy_div, notes, "Backtest luka w górę (S&P 1500) %s" % (label or data.now.date()),
                  data_section(uni, used, empty, missing))


def newest_cache(cache):
    """The day of the newest repo/cache/gap-YYYY-MM-DD folder."""
    days = sorted(n[4:] for n in (os.listdir(cache) if os.path.isdir(cache) else [])
                  if n.startswith("gap-") and os.path.isdir(os.path.join(cache, n)))
    if not days:
        raise GapError("brak folderu gap-RRRR-MM-DD w %s" % cache)
    return days[-1]


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Backtest: gap up on heavy volume, held up to 10 sessions.")
    ap.add_argument("--save", metavar="YYYY-MM-DD", help="also write journal/raport/backtest-gap-YYYY-MM-DD.md")
    ap.add_argument("--root", default=paper_bot.PROJECT, help="folder that holds journal/")
    ap.add_argument("--cache", default=os.path.join(paper_bot.PROJECT, "repo", "cache"))
    ap.add_argument("--offline", action="store_true",
                    help="only the files in repo/cache/gap-<day>, never the network (missing stocks are skipped)")
    ap.add_argument("--day", metavar="YYYY-MM-DD",
                    help="cache folder gap-<day>; default: today, with --offline the newest gap-* folder")
    a = ap.parse_args(argv)
    try:
        if a.save:
            paper_bot.review.parse_date(a.save, "--save")
        if a.day:
            paper_bot.review.parse_date(a.day, "--day")
        now = entry.to_eastern(entry.utc_now())
        day = a.day or (newest_cache(a.cache) if a.offline else now.date().isoformat())
        folder = os.path.join(a.cache, "gap-%s" % day)
        if a.offline and not os.path.isdir(folder):
            raise GapError("nie ma folderu %s" % folder)
        say = lambda text: print(text, file=sys.stderr, flush=True)  # noqa: E731
        say("dane: %s%s" % (folder, " (bez internetu)" if a.offline else ""))
        store = inplay.Store(folder, not a.offline, say)
        text = build(Data(store, now), say, a.save or day)
        if a.save:
            folder = os.path.join(a.root, "journal", "raport")
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, "backtest-gap-%s.md" % a.save), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        print(text)
        return 0
    except (GapError, inplay.InplayError, paper_bot.BotError, entry.EntryError, paper_bot.review.ReviewError, OSError) as e:
        print("backtest_gap.py: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
