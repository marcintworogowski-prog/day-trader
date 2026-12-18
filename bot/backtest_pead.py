#!/usr/bin/env python3
"""Backtest: post-earnings drift (PEAD) after a positive EPS surprise (S&P 500 and 400). Standard library only.

    python bot/backtest_pead.py                       # the report, to the screen
    python bot/backtest_pead.py --save                # also journal/raport/backtest-pead-<today>.md
    python bot/backtest_pead.py --offline --save      # only the cache folder, no network
    python bot/backtest_pead.py --offline --save --universe sp500 --entry next_open
                                  # S&P 500 only, buy at the next session's open; the file gets a suffix:
                                  # backtest-pead-<date>-sp500-next-open.md (no flags: no suffix)

The rule (long only):
- Earnings history per stock from Yahoo's earnings calendar page, the page yfinance's get_earnings_dates
  reads (finance.yahoo.com/calendar/earnings?symbol=..., 100 rows a page, the maximum, page after page):
  date and hour of the announcement (ET), EPS estimate, reported EPS, surprise %.
- Signal: surprise >= +10%, |EPS estimate| >= $0.05, on the reaction day R the close is over $5 and the
  mean turnover (close x volume) of the 50 sessions before R is over $5M.
- R = the session of the announcement when it came before 9:30 ET, otherwise the next session
  (12 AM, an unknown time, counts as after the close).
- Buy at the close of R, sell at the close of R+10, no stop. --entry next_open: buy at the open of R+1
  (the price and turnover filters stay on R), sell at the close of R+10 as before; a place frees only after
  the exit day's close, so a position sold at that close does not make room for a buy at that open.
- --universe sp500: only the S&P 500 (large); default all = S&P 500 + 400.
- --confirm: a signal counts only when on R the close is at least 2% over the previous session's close and
  the turnover (close x volume) of R is at least 1.5 times the mean of the 50 sessions before R. Off by default.
- At most 4 positions at once, $1250 each (whole shares); with more signals, the biggest surprise first.
- $5000 budget, cost each way: large 0.05%, mid 0.10%.

Daily bars come from backtest_gap.py's cache (repo/cache/gap-<day>, the newest one by default); what is
missing is fetched into the same folder, the earnings too (<SYMBOL>.earn.csv.gz). File names Windows
reserves (CON, PRN, AUX, NUL, COM1-9, LPT1-9) get a leading underscore. Each Yahoo request: 20 s timeout,
at most 3 tries with longer pauses, a pause between stocks; then the stock is skipped and listed as missing.
Nothing of the bot is changed: it only reads Yahoo and Wikipedia.
"""

import argparse
import bisect
import datetime
import html
import http.cookiejar
import math
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_bot  # noqa: E402
import backtest_inplay as inplay  # noqa: E402
import backtest_gap as gap  # noqa: E402

entry = paper_bot.entry
DONE = gap.DONE
usd, num, pc = gap.usd, gap.num, gap.pc
BUDGET, POSITION, MAX_POSITIONS = 5000.0, 1250.0, 4
LOOKBACK, MIN_PRICE, MIN_TURNOVER = 50, 5.0, 5e6
SURPRISE, MIN_ESTIMATE = 10.0, 0.05
SURPRISES = (5.0, 10.0, 20.0)
HOLD, HOLDS = 10, (5, 10, 20, 40)
MIN_TRADES = 300
MAX_MONTH = 108000.0
YEAR = 252
OPEN = datetime.time(9, 30)
GROUPS = (("duże", "500", 0.0005), ("średnie", "400", 0.0010))
UNIVERSES = {"all": ("500", "400"), "sp500": ("500",)}
ENTRIES = ("close", "next_open")
CONFIRM_UP, CONFIRM_TURNOVER = 0.02, 1.5        # --confirm: close of R >= +2%, turnover of R >= 1.5x the mean
NO_CONFIRM = "brak potwierdzenia w dniu R (+2% i obrót 1,5x)"
TICKERS = ("TSLA", "NVDA", "AAPL", "MSFT", "AMZN", "META", "GOOGL")   # information only
COST = {g: c for g, _, c in GROUPS}
PARTS = ("część 1", "część 2", "część 3")
TEN = "ostatnie 10 lat"
WHOLE = "cały okres"
LIMIT = 100                  # rows a page (the most yfinance's get_earnings_dates asks for)
MAX_ROWS = 1000              # pages stop here at the latest
TIMEOUT, TRIES, RETRY_PAUSE = gap.TIMEOUT, gap.TRIES, gap.RETRY_PAUSE
COMPANY_PAUSE = 1.0          # seconds between two stocks' earnings requests
PAGE_PAUSE = 1.0             # seconds between two pages of one stock
CALENDAR = "https://finance.yahoo.com/calendar/earnings?symbol=%s&offset=%d&size=%d"
BROWSER = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
WHEN = re.compile(r"([A-Z][a-z]+ \d{1,2}, \d{4}) at (\d{1,2})(?::(\d\d))? ([AP]M)")


class PeadError(Exception):
    pass


def _sleep(seconds):
    time.sleep(seconds)


# ---------------------------------------------------------------- Yahoo earnings

def _float(x):
    t = str(x if x is not None else "").replace(",", "").replace("+", "").strip()
    try:
        v = float(t)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def parse_when(text):
    """"October 20, 2026 at 6 AM EDT" -> naive New York time (EDT and EST are both New York), or None.
    Yahoo gives the hour only (4:30 PM shows as 4 PM)."""
    m = WHEN.search(text or "")
    if not m:
        return None
    try:
        d = datetime.datetime.strptime(m.group(1), "%B %d, %Y")
    except ValueError:
        return None
    h = int(m.group(2)) % 12 + (12 if m.group(4) == "PM" else 0)
    return d.replace(hour=h, minute=int(m.group(3) or 0))


def parse_page(text, sym="?"):
    """One page of finance.yahoo.com/calendar/earnings -> (rows, n): rows [(time ET, "", estimate,
    reported, surprise %)] with a reported EPS; n = all rows of the table (future ones too).
    "We couldn't find any results": ([], 0). A page without the table otherwise: PeadError."""
    m = re.search(r"<table.*?</table>", text, re.S)
    if not m:
        if re.search(r"couldn.t find any results", text):
            return [], 0
        raise PeadError("%s: strona wyników Yahoo bez tabeli" % sym)
    out, n = [], 0
    for tr in re.findall(r"<tr.*?</tr>", m.group(0), re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(cells) < 6:
            continue
        n += 1
        when, est, act, sur = parse_when(cells[2]), _float(cells[3]), _float(cells[4]), _float(cells[5])
        if when is not None and act is not None:
            out.append((when, "", est, act, sur))
    return out, n


def merge(rows):
    """Oldest first, one announcement a day (the one with the most numbers)."""
    days = {}
    for one in rows:
        old = days.get(one[0].date())
        if old is None or sum(x is not None for x in one[2:]) > sum(x is not None for x in old[2:]):
            days[one[0].date()] = one
    return [days[d] for d in sorted(days)]


def encode(rows):
    return "\n".join(["%s,%s,%r,%r,%r" % (t.isoformat(), k, e, a, s) for t, k, e, a, s in rows] or ["#none"]) + "\n"


def decode(text):
    out = []
    for line in text.splitlines():
        if not line or line == "#none":
            continue
        t, k, e, a, s = line.split(",")
        out.append((datetime.datetime.fromisoformat(t), k, _float(e), _float(a), _float(s)))
    return out


class Yahoo(object):
    """The earnings calendar page per stock (the page yfinance's get_earnings_dates reads), the maximum
    page size of 100 rows, page after page. `send(url, timeout)` may be replaced in tests."""

    def __init__(self, send=None, sleep=None):
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.send = send or self._send
        self.sleep = sleep or _sleep

    def _send(self, url, timeout=TIMEOUT):
        # a browser's headers; "Accept: application/json" gives HTTP 406 on Yahoo's text pages
        req = urllib.request.Request(url, headers={"User-Agent": BROWSER, "Accept": "text/html,*/*",
                                                   "Accept-Language": "en-US,en;q=0.9"})
        with self.opener.open(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")

    def page(self, sym, offset):
        """(rows, n) of one page; at most TRIES tries with longer pauses, then PeadError. HTTP 404: none."""
        last = "brak odpowiedzi"
        for k in range(TRIES):
            if k:
                self.sleep(RETRY_PAUSE[min(k - 1, len(RETRY_PAUSE) - 1)])
            try:
                return parse_page(self.send(CALENDAR % (urllib.parse.quote(sym), offset, LIMIT), TIMEOUT), sym)
            except urllib.error.HTTPError as e:
                e.close()
                if e.code == 404:
                    return [], 0
                last = "HTTP %d" % e.code
            except (OSError, ValueError, PeadError) as e:
                last = "%s" % (getattr(e, "reason", None) or e)
        raise PeadError("Yahoo nie odpowiedział po %d próbach (%s)" % (TRIES, last))

    def earnings(self, sym):
        """All announcements with a reported EPS, oldest first."""
        rows, offset = [], 0
        while offset < MAX_ROWS:
            got, n = self.page(sym, offset)
            rows += got
            if n < LIMIT:
                break
            offset += LIMIT
            self.sleep(PAGE_PAUSE)
        return merge(rows)


class Data(gap.Data):
    """gap.Data (Wikipedia lists, daily bars) plus earnings, all in one cache folder."""

    def __init__(self, store, now, yahoo=None, sleep=None):
        gap.Data.__init__(self, store, now)
        self.yahoo = yahoo or Yahoo()
        self.sleep = sleep or _sleep
        self.fetched = 0

    def earnings(self, sym):
        y = entry.yahoo_symbol(sym)

        def load():
            if self.fetched:
                self.sleep(COMPANY_PAUSE)
            self.fetched += 1
            return encode(self.yahoo.earnings(y))
        return decode(self.store.get("%s.earn.csv" % y, load))


def groups_of(which="all"):
    return [g for g in GROUPS if g[1] in UNIVERSES[which]]


def universe(data, which="all"):
    """([(symbol, group)], notes): S&P 500 (large), then S&P 400 (mid); a symbol on both keeps the first.
    which="sp500": the S&P 500 only."""
    out, seen, notes = [], {}, []
    for group, index, _ in groups_of(which):
        syms = inplay.parse_sp500(data.wiki(index))
        if len(syms) < 300:
            raise PeadError("S&P %s: z Wikipedii tylko %d symboli" % (index, len(syms)))
        twice = [s for s in syms if s in seen]
        notes.append("S&P %s (%s): %d symboli%s" % (index, group, len(syms), "" if not twice else
                     ", %d już na liście S&P 500 (zostają duże): %s" % (len(twice), ", ".join(twice))))
        for s in syms:
            if s not in seen:
                seen[s] = group
                out.append((s, group))
    return out, notes


# ---------------------------------------------------------------- signals and trades

def reaction_day(when, timing, calendar):
    """The session R: that of the announcement when it came before 9:30 ET, otherwise the next one.
    A bare midnight (12 AM: time not known) counts as after the close. None past the calendar.
    `timing` is kept for old cache lines and not used."""
    pre = when.time() != datetime.time(0, 0) and when.time() < OPEN
    d = when.date()
    i = bisect.bisect_left(calendar, d) if pre else bisect.bisect_right(calendar, d)
    return calendar[i] if i < len(calendar) else None


def surprise_of(est, act, sur):
    """Yahoo's surprise %, or (reported - estimate) / |estimate| when Yahoo gives none."""
    if sur is not None:
        return sur
    if est is None or act is None or est == 0:
        return None
    return (act - est) / abs(est) * 100


def signals(sym, group, rows, splits, earns, calendar, low=min(SURPRISES), mode="close", confirm=False):
    """(candidates, counts) of one stock; candidates have surprise >= low (the main rule uses SURPRISE).
    mode "next_open": the entry is the open of the session after R (date, price and "after" from there).
    confirm: also the close of R >= CONFIRM_UP over the session before and R's turnover >= CONFIRM_TURNOVER
    times the mean of the LOOKBACK sessions before R."""
    out = []
    counts = {"ogłoszenia z wynikiem": len(earns), "bez prognozy albo |prognoza| < 0,05 $": 0,
              "niespodzianka poniżej 5% (najniższy próg)": 0, "brak notowań w dniu R": 0, "cena lub obrót za niskie": 0}
    if confirm:
        counts[NO_CONFIRM] = 0
    if not rows:
        return out, counts
    f = gap.factors(rows, splits)
    index = {r[0]: i for i, r in enumerate(rows)}
    turn = [0.0]
    for r in rows:
        turn.append(turn[-1] + r[4] * r[5])
    for when, timing, est, act, sur in earns:
        s = surprise_of(est, act, sur)
        if est is None or abs(est) < MIN_ESTIMATE:
            counts["bez prognozy albo |prognoza| < 0,05 $"] += 1
            continue
        if s is None or s < low:
            counts["niespodzianka poniżej 5% (najniższy próg)"] += 1
            continue
        r_day = reaction_day(when, timing, calendar)
        i = index.get(r_day)
        if i is None or i < LOOKBACK:
            counts["brak notowań w dniu R"] += 1
            continue
        raw = rows[i][4] * f[i]
        mean_turn = (turn[i] - turn[i - LOOKBACK]) / LOOKBACK
        if raw <= MIN_PRICE or mean_turn <= MIN_TURNOVER:
            counts["cena lub obrót za niskie"] += 1
            continue
        if confirm and (rows[i][4] < rows[i - 1][4] * (1 + CONFIRM_UP)
                        or rows[i][4] * rows[i][5] < CONFIRM_TURNOVER * mean_turn):
            counts[NO_CONFIRM] += 1
            continue
        c = {"sym": sym, "group": group, "date": r_day, "announced": when, "surprise": s,
             "entry": rows[i][4], "raw": raw, "factor": f[i], "after": rows[i + 1:i + 1 + max(HOLDS)]}
        if mode == "next_open" and i + 1 < len(rows):
            # the entry day j = R+1 is after[0]: its close is the first mark, the exit after[hold-1] = R+hold
            j = i + 1
            c.update({"date": rows[j][0], "entry": rows[j][1], "raw": rows[j][1] * f[j], "factor": f[j],
                      "after": rows[j:j + max(HOLDS)]})
        out.append(c)
    return out, counts


def trade(c, hold=HOLD, cost_x=1.0):
    """One trade in dollars, or None (the data ends first, or $1250 does not buy one share)."""
    if len(c["after"]) < hold:
        return None
    cost = COST[c["group"]] * cost_x
    shares = int(POSITION // (c["raw"] * (1 + cost)))
    if shares < 1:
        return None
    units = shares * c["factor"]                 # the same holding in Yahoo's (split-adjusted) units
    buy = c["entry"] * (1 + cost)
    steps, prev = [(c["date"], units * (c["entry"] - buy))], c["entry"]
    for d, o, h, lo, cl, v in c["after"][:hold - 1]:
        steps.append((d, units * (cl - prev)))
        prev = cl
    d, px = c["after"][hold - 1][0], c["after"][hold - 1][4]
    sell = px * (1 - cost)
    steps.append((d, units * (sell - prev)))
    return {"sym": c["sym"], "group": c["group"], "date": c["date"], "exit": d, "shares": shares,
            "surprise": c["surprise"], "usd": units * (sell - buy), "pct": (sell / buy - 1) * 100,
            "bought": units * buy, "sold": units * sell, "steps": steps}


def simulate(cands, hold=HOLD, cost_x=1.0, threshold=SURPRISE, mode="close"):
    """(trades, counts): surprise >= threshold, at most MAX_POSITIONS at once, the biggest surprise first,
    one position a stock. A position frees its place on its exit day, before that day's close (mode "close"),
    or only after it (mode "next_open": the buy at the open comes before the sell at the close)."""
    mine = [c for c in cands if c["surprise"] >= threshold]
    by_day = {}
    for c in mine:
        by_day.setdefault(c["date"], []).append(c)
    trades, held = [], []
    counts = {"sygnały (niespodzianka ≥ %g%%)" % threshold: len(mine), "brak miejsca": 0, "spółka już w portfelu": 0,
              "dane kończą się przed wyjściem": 0, "1250 $ nie starcza na 1 akcję": 0}
    for d in sorted(by_day):
        held = [t for t in held if t["exit"] > d or (mode == "next_open" and t["exit"] == d)]
        for c in sorted(by_day[d], key=lambda x: (-x["surprise"], x["sym"])):
            if len(held) >= MAX_POSITIONS:
                counts["brak miejsca"] += 1
                continue
            if any(t["sym"] == c["sym"] for t in held):
                counts["spółka już w portfelu"] += 1
                continue
            t = trade(c, hold, cost_x)
            if t is None:
                counts["dane kończą się przed wyjściem" if len(c["after"]) < hold else "1250 $ nie starcza na 1 akcję"] += 1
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


def curve_stats(pnl, calendar, start, end):
    """$ result, yearly %, drawdown and Sharpe of a $5000 account over the sessions start < d <= end.
    Sharpe from the daily dollars / $5000 (the fixed capital), not from the falling account."""
    days = calendar[bisect.bisect_right(calendar, start):bisect.bisect_right(calendar, end)]
    equity = [BUDGET]
    for d in days:
        equity.append(equity[-1] + pnl.get(d, 0.0))
    growth, span = equity[-1] / BUDGET, (end - start).days / 365.25
    return {"usd": equity[-1] - BUDGET, "cagr": (growth ** (1 / span) - 1) * 100 if span > 0 and growth > 0 else None,
            "dd": gap.drawdown(equity), "sharpe": sharpe([pnl.get(d, 0.0) / BUDGET for d in days])}


def stats(trades, calendar, start, end):
    """Trades counted by entry day in start < d <= end; dollars marked to market in the same sessions."""
    mine = [t for t in trades if start < t["date"] <= end]
    s = curve_stats(gap.daily_pnl(trades, calendar), calendar, start, end)
    n = len(mine)
    s.update({"n": n, "win": 100.0 * sum(t["usd"] > 0 for t in mine) / n if n else None,
              "pct": statistics.mean(t["pct"] for t in mine) if n else None})
    return s


def months_between(a, b):
    out, y, m = [], a.year, a.month
    while (y, m) <= (b.year, b.month):
        out.append("%04d-%02d" % (y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def turnover(trades, start, end):
    """{month: $ bought + $ sold} for every month of the period (also months without trades)."""
    out = {m: 0.0 for m in months_between(start, end)}
    for t in trades:
        for d, x in ((t["date"], t["bought"]), (t["exit"], t["sold"])):
            k = "%04d-%02d" % (d.year, d.month)
            if k in out:
                out[k] += x
    return out


def periods(calendar):
    """[(label, start, end)]: three equal parts (by sessions) and the last 10 years; start is the session
    before the first one of the period (calendar[0] is the start of the whole)."""
    n = len(calendar) - 1
    cut = [0, n // 3, 2 * n // 3, n]
    out = [(PARTS[k], calendar[cut[k]], calendar[cut[k + 1]]) for k in range(3) if cut[k + 1] > cut[k]]
    ten = gap.years_back(calendar[-1], 10)
    i = bisect.bisect_right(calendar, ten)
    if 0 < i < len(calendar):
        out.append((TEN, calendar[i - 1], calendar[-1]))
    return out


def verdict(n, parts, spy, max_month):
    """(GO?, [reasons against]). parts, spy: {period: stats}."""
    why = []
    if n < MIN_TRADES:
        why.append("tylko %d transakcji (potrzeba co najmniej %d)" % (n, MIN_TRADES))
    missing = [p for p in PARTS if p not in parts]
    if missing:
        why.append("brak danych dla: %s" % ", ".join(missing))
    bad = [p for p in PARTS if p in parts and parts[p]["usd"] <= 0]
    if bad:
        why.append("wynik po kosztach nie jest dodatni w: %s" % ", ".join(bad))
    a, b = parts.get(TEN, {}).get("sharpe"), spy.get(TEN, {}).get("sharpe")
    if a is None or b is None or a <= b:
        why.append("Sharpe w ostatnich 10 latach %s nie jest lepszy niż SPY %s" % (num(a), num(b)))
    if max_month > MAX_MONTH:
        why.append("obrót w jednym z miesięcy %s przekracza %s" % (usd(max_month), usd(MAX_MONTH)))
    return not why, why


# ---------------------------------------------------------------- the report

HEAD = ["| | transakcje | % zyskownych | średnio % | wynik $ | rocznie | maks. obsunięcie | Sharpe |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |"]


def row(label, s):
    return "| %s | %d | %s | %s | %s | %s | -%.2f%% | %s |" % (
        label, s["n"], "brak" if s["win"] is None else "%.1f%%" % s["win"], pc(s["pct"]),
        usd(s["usd"]), pc(s["cagr"]), s["dd"], num(s["sharpe"]))


def spy_stats(spy_rows, spy_div, a, b):
    """gap.hold_spy, with Sharpe from the daily returns (the same as gap's for a compounding account)."""
    return gap.hold_spy(spy_rows, spy_div, a, b)


def spy_row(s):
    return "| SPY kup i trzymaj (dywidendy) | | | | %s | %s | -%.2f%% | %s |" % (
        usd(s["usd"]), pc(s["cagr"]), s["dd"], num(s["sharpe"]))


def report(cands, spy_rows, spy_div, first, notes, title, data_lines=(), sig_counts=None,
           which="all", mode="close", confirm=False):
    """first: the first announcement with a reported EPS (the start of the period)."""
    calendar = [r[0] for r in spy_rows if r[0] >= first]
    before = [r[0] for r in spy_rows if r[0] < first]
    if before:
        calendar = [before[-1]] + calendar          # the session before, as the start of the curve
    if len(calendar) < 4:
        raise PeadError("SPY: za mało danych od %s" % first)
    trades, counts = simulate(cands, mode=mode)
    parts = periods(calendar)
    whole = (WHOLE, calendar[0], calendar[-1])
    groups = [g for g, _, _ in groups_of(which)]
    lists = "z dzisiejszych list S&P 500 i S&P 400" if which == "all" else "z dzisiejszej listy S&P 500"
    variant = "" if (which, mode, confirm) == ("all", "close", False) else " Wariant: %s, wejście %s%s." % (
        "tylko S&P 500" if which == "sp500" else "S&P 500 + 400",
        "na zamknięciu dnia reakcji R" if mode == "close" else "po cenie otwarcia sesji R+1",
        "" if not confirm else ", z potwierdzeniem w dniu R (zamknięcie co najmniej +%d%% wobec poprzedniej "
        "sesji i obrót co najmniej %sx średniej z %d sesji przed R); osobny portfel" % (
            CONFIRM_UP * 100, ("%g" % CONFIRM_TURNOVER).replace(".", ","), LOOKBACK))
    total = {p: stats(trades, calendar, a, b) for p, a, b in parts}
    spy = {p: spy_stats(spy_rows, spy_div, a, b) for p, a, b in parts}
    flows = turnover(trades, calendar[1], calendar[-1])
    vals = list(flows.values()) or [0.0]
    max_month = max(vals)
    ok, why = verdict(len(trades), total, spy, max_month)
    first_day = calendar[1]

    L = ["# %s" % title, "",
         "Pytanie: czy po pozytywnej niespodziance w wynikach (EPS co najmniej %d%% ponad prognozę) kurs dalej "
         "rośnie przez %d sesji (dryf po wynikach, PEAD)? Spółki %s, historia "
         "wyników i dzienne notowania z Yahoo. Okres danych: %s do %s (od pierwszego dostępnego ogłoszenia, %s). "
         "Tylko papier, bot i limity bez zmian.%s" % (SURPRISE, HOLD, lists, first_day, calendar[-1], first,
                                                     variant), "",
         "## Werdykt: %s" % ("GO" if ok else "NO-GO"), ""]
    if ok:
        L.append("Co najmniej %d transakcji, wynik po kosztach dodatni w każdej z trzech części okresu, Sharpe "
                 "w ostatnich 10 latach (%s) lepszy niż SPY (%s), obrót miesięczny najwyżej %s." % (
                     MIN_TRADES, num(total[TEN]["sharpe"]), num(spy[TEN]["sharpe"]), usd(max_month)))
    else:
        L += ["- %s%s." % (w[0].upper(), w[1:]) for w in why]
    L += ["", "Warunki GO: łącznie co najmniej %d transakcji, wynik po kosztach dodatni w każdej z trzech równych "
          "części okresu, Sharpe w ostatnich 10 latach lepszy niż SPY kup i trzymaj z dywidendami i obrót w żadnym "
          "miesiącu nie większy niż %s." % (MIN_TRADES, usd(MAX_MONTH)),
          "", "**Uwaga: błąd przeżywalności.** Listy spółek są dzisiejsze. Spółki, które w tym okresie zbankrutowały, "
          "zostały przejęte albo wypadły z indeksów, nie są w teście, a te, które dziś są w indeksach, w przeszłości "
          "zwykle rosły. To zawyża wynik, najbardziej we wczesnych latach%s." % (
              " i w grupie średnich spółek" if which == "all" else "")]

    L += ["", "## Wyniki (po kosztach)", ""]
    for p, a, b in [whole] + parts:
        L += ["### %s (%s do %s)" % (p, calendar[calendar.index(a) + 1], b), ""] + HEAD
        L.append(row("**łącznie**", stats(trades, calendar, a, b)))
        for g in groups:
            L.append(row(g, stats([t for t in trades if t["group"] == g], calendar, a, b)))
        L += [spy_row(spy_stats(spy_rows, spy_div, a, b)), ""]
    L += ["Wynik $, rocznie i obsunięcie: rachunek %s na zamknięciu każdej sesji (bez reinwestowania). Sharpe: "
          "dzienny wynik $ / %s. Wiersz grupy to tylko jej transakcje z tego samego portfela (te same 4 miejsca). "
          "Transakcja należy do okresu według dnia wejścia; dolary według dnia, w którym powstały." % (
              usd(BUDGET), usd(BUDGET))]

    L += ["", "## Porównanie z SPY kup i trzymaj (z dywidendami)", "",
          "| okres | reguła: rocznie | SPY: rocznie | reguła: Sharpe | SPY: Sharpe | reguła: obsunięcie | SPY: obsunięcie |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for p, a, b in [whole] + parts:
        x, y = stats(trades, calendar, a, b), spy_stats(spy_rows, spy_div, a, b)
        L.append("| %s | %s | %s | %s | %s | -%.2f%% | -%.2f%% |" % (
            p, pc(x["cagr"]), pc(y["cagr"]), num(x["sharpe"]), num(y["sharpe"]), x["dd"], y["dd"]))

    over = sorted(m for m, v in flows.items() if v > MAX_MONTH)
    L += ["", "## Obrót miesięczny (kupno + sprzedaż)", "", "| | wartość |", "| --- | --- |",
          "| średni | %s |" % usd(statistics.mean(vals)),
          "| maksymalny | %s%s |" % (usd(max_month), "" if not flows else " (%s)" % max(flows, key=flows.get)),
          "| miesiące powyżej %s | %d z %d%s |" % (usd(MAX_MONTH), len(over), len(flows),
                                                  "" if not over else ": " + ", ".join(over))]

    L += ["", "## Sygnały", "", "| | liczba |", "| --- | --- |"]
    L += ["| %s | %d |" % (k, v) for k, v in (sig_counts or {}).items()]
    L += ["| %s | %d |" % (k, v) for k, v in counts.items()]
    L += ["| transakcje | %d |" % len(trades)]
    L += ["| - w tym grupa %s | %d |" % (g, sum(t["group"] == g for t in trades)) for g in groups]

    if confirm:
        L += ["", "## Wybrane spółki (tylko informacyjnie, nie wpływa na werdykt)", "",
              "| spółka | transakcje | średnio % |", "| --- | --- | --- |"]
        for sym in TICKERS:
            mine = [t for t in trades if t["sym"] == sym]
            L.append("| %s | %d | %s |" % (sym, len(mine), pc(statistics.mean(t["pct"] for t in mine))
                                          if mine else "brak"))
        L += ["", "Transakcje głównego wariantu (cały okres), średni wynik % po kosztach."]

    L += ["", "## Wrażliwość (tylko informacyjnie, nie wpływa na werdykt)", "",
          "Każda komórka: transakcje / wynik $ / rocznie / Sharpe.", ""]
    variants = [("główny wariant", trades)] + [
        (lab, simulate(cands, h, x, s, mode)[0]) for lab, h, x, s in (
            ("koszty x0", HOLD, 0.0, SURPRISE), ("koszty x2", HOLD, 2.0, SURPRISE),
            ("trzymanie 5", 5, 1.0, SURPRISE), ("trzymanie 20", 20, 1.0, SURPRISE),
            ("trzymanie 40", 40, 1.0, SURPRISE),
            ("niespodzianka ≥ 5%", HOLD, 1.0, 5.0), ("niespodzianka ≥ 20%", HOLD, 1.0, 20.0))]
    L += ["| okres | %s |" % " | ".join(v[0] for v in variants), "| --- |" + " --- |" * len(variants)]
    for p, a, b in [whole] + parts:
        cells = []
        for _, v in variants:
            s = stats(v, calendar, a, b)
            cells.append("%d / %s / %s / %s" % (s["n"], usd(s["usd"]), pc(s["cagr"]), num(s["sharpe"])))
        L.append("| %s | %s |" % (p, " | ".join(cells)))

    L += ["", "## Dane", ""] + list(data_lines) + ([""] if data_lines else []) + ["- %s." % x for x in notes]
    L += ["", "## Założenia i ograniczenia", "",
          "- Historia wyników: strona kalendarza wyników Yahoo (ta sama, którą czyta yfinance `get_earnings_dates`), "
          "po %d wierszy na stronę, wszystkie strony; Yahoo podaje zwykle ok. 27 lat (od 1999-2000 r.). Niespodzianka "
          "%% z Yahoo (gdy jej brak: (faktyczny - prognoza) / |prognoza|)." % LIMIT,
          "- Dzień reakcji R: sesja ogłoszenia, gdy było przed 9:30 ET, inaczej następna sesja. Yahoo podaje tylko "
          "pełną godzinę (\"9 AM\" może znaczyć 9:45); wtedy wejście i tak jest na zamknięciu, już po wiadomości. "
          "Ogłoszenie o północy (12 AM, godzina nieznana) liczone jako po zamknięciu, żeby nie kupować przed wiadomością."
          if mode == "close" else
          "- Dzień reakcji R: sesja ogłoszenia, gdy było przed 9:30 ET, inaczej następna sesja. Yahoo podaje tylko "
          "pełną godzinę (\"9 AM\" może znaczyć 9:45). Ogłoszenie o północy (12 AM, godzina nieznana) liczone jako "
          "po zamknięciu. Wejście po cenie otwarcia sesji R+1 (dzień po dniu reakcji), bez kosztu aukcji zamknięcia.",
          "- Filtr ceny (> 5 $) i wielkość pozycji na cenie z dnia R (Yahoo podaje ceny po splitach; cofnięto je o "
          "splity). Średni obrót z 50 sesji przed R (bez R). Wejście na zamknięciu R to założenie, że zlecenie "
          "trafia na aukcję zamknięcia."
          if mode == "close" else
          "- Filtr ceny (> 5 $) na cenie zamknięcia z dnia R, wielkość pozycji na cenie otwarcia R+1 (Yahoo podaje "
          "ceny po splitach; cofnięto je o splity). Średni obrót z 50 sesji przed R (bez R). Wejście na otwarciu R+1 "
          "to założenie, że zlecenie trafia na aukcję otwarcia. Pozycja sprzedana na zamknięciu zwalnia miejsce "
          "dopiero od następnej sesji.",
          "- Wyjście na zamknięciu R+%d (sesje spółki), bez stopu. Koszt na stronę: %s "
          "(spread i poślizg), bez prowizji i podatków, gotówka bez odsetek. Całe akcje, najwyżej %s na pozycję, "
          "najwyżej %d naraz, jedna pozycja na spółkę." % (
              HOLD, "duże 0,05%, średnie 0,10%" if which == "all" else "0,05%", usd(POSITION), MAX_POSITIONS),
          "- Ceny Yahoo bez korekty o dywidendy; dywidendy w trakcie transakcji nie są doliczane. "
          "SPY kup i trzymaj z dywidendami (reinwestowanymi).",
          "- Sharpe: dzienne zwroty, razy pierwiastek z 252, stopa wolna od ryzyka 0. Trzy części okresu mają tyle samo sesji.",
          "", DONE]
    return "\n".join(L) + "\n"


def data_section(uni, used, no_hist, no_daily, missing, which="all"):
    """The "Dane" lines. missing: {symbol: why} (earnings or daily bars not fetched)."""
    L = ["| grupa | na liście | użyte | bez historii wyników | za mało notowań | brakuje (nie pobrano) |",
         "| --- | --- | --- | --- | --- | --- |"]
    for g, _, _ in groups_of(which):
        mine = [s for s, x in uni if x == g]
        L.append("| %s | %d | %d | %d | %d | %d |" % (
            g, len(mine), sum(s in used for s in mine), sum(s in no_hist for s in mine),
            sum(s in no_daily for s in mine), sum(s in missing for s in mine)))
    L.append("| **razem** | %d | %d | %d | %d | %d |" % (len(uni), len(used), len(no_hist), len(no_daily), len(missing)))
    L += ["", "Bez historii wyników w Yahoo (żadnego ogłoszenia z faktycznym EPS): %d spółek: %s." % (
        len(no_hist), ", ".join(sorted(no_hist)) or "brak"),
          "", "Za mało notowań (do %d sesji albo brak): %s." % (LOOKBACK, ", ".join(sorted(no_daily)) or "brak"),
          "", "Brakujące spółki (po %d nieudanych próbach albo bez pliku w pamięci podręcznej): %s." % (
              TRIES, ", ".join("%s (%s)" % (s, missing[s]) for s in sorted(missing)) or "brak")]
    return L


ERRORS = (PeadError, gap.GapError, entry.EntryError, inplay.InplayError, OSError, ValueError)


def build(data, say=None, label=None, which="all", mode="close", confirm=False):
    say = say or (lambda text: None)
    uni, notes = universe(data, which)
    spy_rows, _, spy_div = data.daily("SPY")
    calendar = [r[0] for r in spy_rows]
    if not calendar:
        raise PeadError("SPY: brak notowań")
    cands, used, no_hist, no_daily, missing = [], set(), set(), set(), {}
    sig = {}
    first = None
    for i, (sym, group) in enumerate(uni, 1):
        if i % 100 == 0:
            say("spółki: %d z %d" % (i, len(uni)))
        try:
            earns = data.earnings(sym)
        except ERRORS as e:
            missing[sym] = "wyniki: %s" % e
            say("pominięto %s: %s" % (sym, e))
            continue
        if not earns:
            no_hist.add(sym)
            continue
        try:
            rows, splits, _ = data.daily(sym)
        except ERRORS as e:
            missing[sym] = "notowania: %s" % e
            say("pominięto %s: %s" % (sym, e))
            continue
        if len(rows) <= LOOKBACK:
            no_daily.add(sym)
            continue
        used.add(sym)
        first = min(first or earns[0][0].date(), earns[0][0].date())
        got, c = signals(sym, group, rows, splits, earns, calendar, mode=mode, confirm=confirm)
        cands += got
        for k, v in c.items():
            sig[k] = sig.get(k, 0) + v
    if first is None:
        raise PeadError("żadna spółka nie ma historii wyników i notowań")
    first = max(first, calendar[0])
    notes = notes + ["Dane: Yahoo (kalendarz wyników: data i godzina, prognoza i faktyczny EPS, niespodzianka %; "
                     "dzienne notowania i splity; dywidendy SPY), listy z Wikipedii z dnia pobrania; "
                     "pamięć podręczna wspólna z backtest_gap.py"]
    title = "Backtest dryf po wynikach (PEAD, %s) %s" % (
        "S&P 500 + 400" if which == "all" else "S&P 500", label or data.now.date())
    if mode != "close":
        title += " (wejście: otwarcie R+1)"
    if confirm:
        title += " (z potwierdzeniem)"
    return report(cands, spy_rows, spy_div, first, notes, title,
                  data_section(uni, used, no_hist, no_daily, missing, which), sig, which, mode, confirm)


def suffix(which="all", mode="close", confirm=False):
    """"" without flags (the old file name), otherwise e.g. "-sp500-next-open" or "-sp500-next-open-confirm"."""
    if (which, mode, confirm) == ("all", "close", False):
        return ""
    return "-%s-%s%s" % (which, mode.replace("_", "-"), "-confirm" if confirm else "")


def main(argv=None, yahoo=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    now = entry.to_eastern(entry.utc_now())
    ap = argparse.ArgumentParser(description="Backtest: post-earnings drift after a positive EPS surprise.")
    ap.add_argument("--save", nargs="?", const=now.date().isoformat(), metavar="YYYY-MM-DD",
                    help="also write journal/raport/backtest-pead-<date>.md (default: today)")
    ap.add_argument("--root", default=paper_bot.PROJECT, help="folder that holds journal/")
    ap.add_argument("--cache", default=os.path.join(paper_bot.PROJECT, "repo", "cache"))
    ap.add_argument("--offline", action="store_true",
                    help="only the files in the cache folder, never the network (missing stocks are skipped)")
    ap.add_argument("--day", metavar="YYYY-MM-DD",
                    help="cache folder gap-<day>; default: the newest gap-* folder (today when there is none)")
    ap.add_argument("--universe", choices=sorted(UNIVERSES), default="all",
                    help="all = S&P 500 + 400 (default), sp500 = S&P 500 only")
    ap.add_argument("--entry", choices=ENTRIES, default="close",
                    help="close = buy at the close of R (default), next_open = at the open of R+1")
    ap.add_argument("--confirm", action="store_true",
                    help="only signals with R's close >= +2%% over the day before and R's turnover >= 1.5x the "
                         "mean of the 50 sessions before R (default: off)")
    a = ap.parse_args(argv)
    try:
        if a.save:
            paper_bot.review.parse_date(a.save, "--save")
        if a.day:
            paper_bot.review.parse_date(a.day, "--day")
        try:
            day = a.day or gap.newest_cache(a.cache)
        except gap.GapError:
            if a.offline:
                raise
            day = now.date().isoformat()
        folder = os.path.join(a.cache, "gap-%s" % day)
        if a.offline and not os.path.isdir(folder):
            raise PeadError("nie ma folderu %s" % folder)
        say = lambda text: print(text, file=sys.stderr, flush=True)  # noqa: E731
        say("dane: %s%s" % (folder, " (bez internetu)" if a.offline else ""))
        store = inplay.Store(folder, not a.offline, say)
        text = build(Data(store, now, yahoo), say, a.save or now.date().isoformat(), a.universe, a.entry, a.confirm)
        if a.save:
            out = os.path.join(a.root, "journal", "raport")
            os.makedirs(out, exist_ok=True)
            with open(os.path.join(out, "backtest-pead-%s%s.md" % (a.save, suffix(a.universe, a.entry, a.confirm))), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        print(text)
        return 0
    except (PeadError, gap.GapError, inplay.InplayError, paper_bot.BotError, entry.EntryError,
            paper_bot.review.ReviewError, OSError) as e:
        print("backtest_pead.py: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
