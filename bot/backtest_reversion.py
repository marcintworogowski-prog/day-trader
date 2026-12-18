#!/usr/bin/env python3
"""Backtest: mean reversion with RSI(2) in an uptrend (S&P 500). Standard library only.

    python bot/backtest_reversion.py                       # the report, to the screen
    python bot/backtest_reversion.py --save                # also journal/raport/backtest-reversion-<today>.md
    python bot/backtest_reversion.py --save --offline      # only the cache folder, no network
    python bot/backtest_reversion.py --save --market eu    # DAX 40 + AEX 25 in EUR (see below)

The rule (long only, fixed before the test):
- Stocks: today's S&P 500 list (Wikipedia), daily bars from Yahoo.
- Signal at the close of session t: close > the 200-day simple average, RSI(2) < 10 (Wilder), the close
  (before later splits) over $5 and the mean turnover (close x volume) of the 50 sessions up to t over $5M.
- Buy at the open of t+1. Sell at the close of the first session (the entry day counts as the first) whose
  close is over the 5-day simple average of that day, or at the close of the 5th session, whichever comes
  first. No stop.
- At most 4 positions at once, $1250 each (whole shares), one position a stock; with more signals the lowest
  RSI(2) first. A place frees only after the exit day's close (the buy at the open comes first).
- $5000 budget, cost 0.05% each way.

GO (fixed before the test): at least 300 trades, a positive result after costs in each of three equal parts
of the period, a Sharpe ratio of the last 10 years at least as good as SPY buy and hold with dividends, and
no month with more than $108,000 turnover.

--market eu (fixed before the test): today's DAX 40 and AEX 25 lists (Wikipedia; no France, Italy, Spain or
the UK because of their transaction taxes), Yahoo daily bars with the suffixes .DE and .AS (Stooq only as a
fallback), its own cache repo/cache/eu-<day>. The same rule in EUR: 1250 EUR a position, 5000 EUR, 4 positions,
price over 5 EUR, turnover over 5M EUR, cost 0.10% each way. Benchmark ^GDAXI (a total return index, no
currency conversion). GO: at least 300 trades, a positive result in each part, a Sharpe ratio of the last
10 years of at least 1.0 and at least the benchmark's, the yearly result of the last 10 years minus 3
percentage points (survivorship stress) still positive, no month over 108,000 EUR turnover.

Daily bars come from backtest_gap.py's cache (repo/cache/gap-<day>, the newest one by default), the same
functions as backtest_pead.py. Nothing of the bot is changed: it only reads Yahoo and Wikipedia.
"""

import argparse
import html
import datetime
import os
import re
import statistics
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_pead as pead  # noqa: E402

gap, inplay, paper_bot, entry = pead.gap, pead.inplay, pead.paper_bot, pead.entry
DONE = gap.DONE
usd, num, pc = gap.usd, gap.num, gap.pc
BUDGET, POSITION, MAX_POSITIONS = pead.BUDGET, pead.POSITION, pead.MAX_POSITIONS
LOOKBACK, MIN_PRICE, MIN_TURNOVER = 50, 5.0, 5e6
TREND, FAST, RSI_N = 200, 5, 2
RSI_MAX = 10.0
RSI_LEVELS = (5.0, 10.0, 15.0)
HOLD, HOLDS = 5, (3, 5, 10)
COST = 0.0005
GROUP = "duże"
MIN_TRADES, MAX_MONTH = pead.MIN_TRADES, pead.MAX_MONTH
PARTS, TEN, WHOLE = pead.PARTS, pead.TEN, pead.WHOLE
SMA_EXIT, TIME_EXIT = "zamknięcie > średnia 5 dni", "po %d sesjach"




def euro(x):
    return "brak" if x is None else "%s%s EUR" % ("-" if x < -0.004 else "", "{:,.2f}".format(abs(x)))


# What differs between the markets. "us" is the main variant (its report stays word for word the same).
MARKETS = {
    "us": {"name": "us", "cost": COST, "money": usd, "cur": "$", "cost_text": "0,05%",
           "bench": "SPY", "bench_row": "SPY kup i trzymaj (dywidendy)",
           "bench_long": "SPY kup i trzymaj z dywidendami", "bench_cmp": "SPY kup i trzymaj (z dywidendami)",
           "min_sharpe": None, "stress": None, "prefix": "gap", "file": "backtest-reversion-%s.md"},
    "eu": {"name": "eu", "cost": 0.0010, "money": euro, "cur": "EUR", "cost_text": "0,10%",
           "bench": "DAX (^GDAXI)", "bench_row": "DAX kup i trzymaj (^GDAXI, indeks dochodowy)",
           "bench_long": "DAX kup i trzymaj (^GDAXI, indeks dochodowy: dywidendy w indeksie)",
           "bench_cmp": "DAX kup i trzymaj (^GDAXI, indeks dochodowy)",
           "min_sharpe": 1.0, "stress": 3.0, "prefix": "eu", "file": "backtest-reversion-eu-%s.md"},
}
US = MARKETS["us"]
# Today's index lists (Wikipedia, table id="constituents") and the Yahoo suffix of each.
EU_INDEXES = (("DAX 40", "dax", "https://en.wikipedia.org/wiki/DAX", ".DE", 35),
              ("AEX 25", "aex", "https://en.wikipedia.org/wiki/AEX_index", ".AS", 20))
EU_BENCH = "^GDAXI"
STOOQ = "https://stooq.com/q/d/l/?s=%s&i=d"
STOOQ_SUFFIX = {".DE": ".de", ".AS": ".nl"}


def no_share(mk):
    return "1250 %s nie starcza na 1 akcję" % mk["cur"]


class ReversionError(Exception):
    pass


# ---------------------------------------------------------------- indicators

def sma(values, n):
    """Simple average of the last n values (the current one included); None for the first n-1."""
    out, total = [None] * len(values), 0.0
    for i, v in enumerate(values):
        total += v
        if i >= n:
            total -= values[i - n]
        if i >= n - 1:
            out[i] = total / n
    return out


def rsi(values, n=RSI_N):
    """Wilder's RSI: the first averages are plain means of the first n changes, then
    avg = (avg x (n-1) + today) / n. No losses: 100 (50 when there was no change at all). None before n."""
    out = [None] * len(values)
    if len(values) <= n:
        return out
    ch = [b - a for a, b in zip(values, values[1:])]
    g = sum(max(x, 0.0) for x in ch[:n]) / n
    lo = sum(max(-x, 0.0) for x in ch[:n]) / n
    for i in range(n, len(values)):
        if i > n:
            x = ch[i - 1]
            g = (g * (n - 1) + max(x, 0.0)) / n
            lo = (lo * (n - 1) + max(-x, 0.0)) / n
        out[i] = (100.0 if g > 0 else 50.0) if lo == 0 else 100.0 - 100.0 / (1.0 + g / lo)
    return out


# ---------------------------------------------------------------- signals and trades

def signals(sym, rows, splits, low=max(RSI_LEVELS)):
    """(candidates, counts) of one stock; candidates have RSI(2) < low (the main rule uses RSI_MAX).
    A candidate's date is the entry day t+1; `after` holds the rows from t+1 on with their 5-day average."""
    counts = {"sesje nad średnią 200 dni z RSI(2) < %g (najwyższy próg)" % low: 0,
              "odrzucone: cena lub obrót za niskie": 0, "odrzucone: brak sesji t+1 albo ceny otwarcia": 0}
    out = []
    if len(rows) <= TREND:
        return out, counts
    f = gap.factors(rows, splits)
    closes = [r[4] for r in rows]
    trend, fast, r2 = sma(closes, TREND), sma(closes, FAST), rsi(closes)
    turn = [0.0]
    for r in rows:
        turn.append(turn[-1] + r[4] * r[5])
    for i in range(TREND - 1, len(rows)):
        if r2[i] is None or not closes[i] > trend[i] or not r2[i] < low:
            continue
        key = list(counts)[0]
        counts[key] += 1
        mean_turn = (turn[i + 1] - turn[i + 1 - LOOKBACK]) / LOOKBACK
        if closes[i] * f[i] <= MIN_PRICE or mean_turn <= MIN_TURNOVER:
            counts["odrzucone: cena lub obrót za niskie"] += 1
            continue
        j = i + 1
        if j >= len(rows) or rows[j][1] <= 0:
            counts["odrzucone: brak sesji t+1 albo ceny otwarcia"] += 1
            continue
        out.append({"sym": sym, "group": GROUP, "signal": rows[i][0], "date": rows[j][0], "rsi": r2[i],
                    "entry": rows[j][1], "raw": rows[j][1] * f[j], "factor": f[j],
                    "after": [(r, fast[k]) for k, r in enumerate(rows[j:j + max(HOLDS)], j)]})
    return out, counts


def exit_index(after, hold=HOLD):
    """(k, why): the exit is at the close of after[k]; None when the data ends first."""
    for k in range(min(hold, len(after))):
        r, avg = after[k]
        if avg is not None and r[4] > avg:
            return k, SMA_EXIT
    if len(after) < hold:
        return None, None
    return hold - 1, TIME_EXIT % hold


def trade(c, hold=HOLD, cost_x=1.0, mk=US):
    """One trade in dollars (EUR for eu), or a reason string (the data ends first, or 1250 does not buy
    one share)."""
    k, why = exit_index(c["after"], hold)
    if k is None:
        return "dane kończą się przed wyjściem"
    cost = mk["cost"] * cost_x
    shares = int(POSITION // (c["raw"] * (1 + cost)))
    if shares < 1:
        return no_share(mk)
    units = shares * c["factor"]                 # the same holding in Yahoo's (split-adjusted) units
    buy = c["entry"] * (1 + cost)
    steps, prev = [(c["date"], units * (c["entry"] - buy))], c["entry"]
    for r, _ in c["after"][:k]:
        steps.append((r[0], units * (r[4] - prev)))
        prev = r[4]
    d, px = c["after"][k][0][0], c["after"][k][0][4]
    sell = px * (1 - cost)
    steps.append((d, units * (sell - prev)))
    return {"sym": c["sym"], "group": GROUP, "date": c["date"], "exit": d, "shares": shares, "rsi": c["rsi"],
            "days": k + 1, "why": why, "usd": units * (sell - buy), "pct": (sell / buy - 1) * 100,
            "bought": units * buy, "sold": units * sell, "steps": steps}


def simulate(cands, hold=HOLD, cost_x=1.0, threshold=RSI_MAX, mk=US):
    """(trades, counts): RSI(2) < threshold, at most MAX_POSITIONS at once, the lowest RSI(2) first, one
    position a stock. A position sold at a close still holds its place at that day's open."""
    mine = [c for c in cands if c["rsi"] < threshold]
    by_day = {}
    for c in mine:
        by_day.setdefault(c["date"], []).append(c)
    trades, held = [], []
    counts = {"sygnały (RSI(2) < %g)" % threshold: len(mine), "brak miejsca": 0, "spółka już w portfelu": 0,
              "dane kończą się przed wyjściem": 0, no_share(mk): 0}
    for d in sorted(by_day):
        held = [t for t in held if t["exit"] >= d]
        for c in sorted(by_day[d], key=lambda x: (x["rsi"], x["sym"])):
            if len(held) >= MAX_POSITIONS:
                counts["brak miejsca"] += 1
                continue
            if any(t["sym"] == c["sym"] for t in held):
                counts["spółka już w portfelu"] += 1
                continue
            t = trade(c, hold, cost_x, mk)
            if isinstance(t, str):
                counts[t] += 1
                continue
            held.append(t)
            trades.append(t)
    return trades, counts


# ---------------------------------------------------------------- the report

def verdict(n, parts, spy, max_month, mk=US):
    """(GO?, [reasons against]); Sharpe of the last 10 years at least as good as the benchmark's (>=).
    eu also: that Sharpe at least mk["min_sharpe"] and the yearly result of the last 10 years minus
    mk["stress"] percentage points still above 0."""
    money = mk["money"]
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
    if a is None or b is None or a < b:
        why.append("Sharpe w ostatnich 10 latach %s jest niższy niż %s %s" % (num(a), mk["bench"], num(b)))
    if mk["min_sharpe"] is not None and (a is None or a < mk["min_sharpe"]):
        why.append("Sharpe w ostatnich 10 latach %s jest niższy niż %s" % (num(a), num(mk["min_sharpe"])))
    if mk["stress"] is not None:
        y = parts.get(TEN, {}).get("cagr")
        if y is None or y - mk["stress"] <= 0:
            why.append("wynik roczny z ostatnich 10 lat %s po odjęciu %s pkt proc. (stres przeżywalności) to %s, "
                       "nie jest dodatni" % (pc(y), ("%g" % mk["stress"]).replace(".", ","),
                                              "brak" if y is None else pc(y - mk["stress"])))
    if max_month > MAX_MONTH:
        why.append("obrót w jednym z miesięcy %s przekracza %s" % (money(max_month), money(MAX_MONTH)))
    return not why, why


def head(mk):
    if mk is US:
        return pead.HEAD
    return [pead.HEAD[0].replace("wynik $", "wynik %s" % mk["cur"]), pead.HEAD[1]]


def row(label, s, mk=US):
    if mk is US:
        return pead.row(label, s)
    return "| %s | %d | %s | %s | %s | %s | -%.2f%% | %s |" % (
        label, s["n"], "brak" if s["win"] is None else "%.1f%%" % s["win"], pc(s["pct"]),
        mk["money"](s["usd"]), pc(s["cagr"]), s["dd"], num(s["sharpe"]))


def bench_row(s, mk=US):
    if mk is US:
        return pead.spy_row(s)
    return "| %s | | | | %s | %s | -%.2f%% | %s |" % (
        mk["bench_row"], mk["money"](s["usd"]), pc(s["cagr"]), s["dd"], num(s["sharpe"]))


def report(cands, spy_rows, spy_div, first, notes, title, data_lines=(), sig_counts=None, mk=US):
    """first: the first session a signal can come on (200 sessions of history). spy_rows: the benchmark
    (SPY, or ^GDAXI for eu), whose sessions are the calendar."""
    money, cur, bench = mk["money"], mk["cur"], mk["bench"]
    eu = mk is not US
    calendar = [r[0] for r in spy_rows if r[0] >= first]
    before = [r[0] for r in spy_rows if r[0] < first]
    if before:
        calendar = [before[-1]] + calendar          # the session before, as the start of the curve
    if len(calendar) < 4:
        raise ReversionError("%s: za mało danych od %s" % (bench, first))
    trades, counts = simulate(cands, mk=mk)
    parts = pead.periods(calendar)
    whole = (WHOLE, calendar[0], calendar[-1])
    total = {p: pead.stats(trades, calendar, a, b) for p, a, b in parts}
    spy = {p: pead.spy_stats(spy_rows, spy_div, a, b) for p, a, b in parts}
    flows = pead.turnover(trades, calendar[1], calendar[-1])
    vals = list(flows.values()) or [0.0]
    max_month = max(vals)
    ok, why = verdict(len(trades), total, spy, max_month, mk)
    universe = ("Spółki z dzisiejszych list DAX 40 i AEX 25 (bez Francji, Włoch, Hiszpanii i Wielkiej Brytanii "
                "z powodu podatków od transakcji), dzienne notowania z Yahoo (.DE i .AS), handel w EUR"
                if eu else "Spółki z dzisiejszej listy S&P 500, dzienne notowania z Yahoo")

    L = ["# %s" % title, "",
         "Pytanie: czy kupno akcji w trendzie wzrostowym (zamknięcie nad średnią %d dni) po krótkim spadku "
         "(RSI(2) poniżej %g) na otwarciu następnej sesji i sprzedaż po odbiciu (zamknięcie nad średnią %d dni, "
         "najpóźniej po %d sesjach) daje lepszy wynik niż %s? %s. Okres danych: %s do %s (od pierwszej sesji "
         "z %d sesjami historii). Tylko papier, bot i limity bez zmian." % (
             TREND, RSI_MAX, FAST, HOLD, bench, universe, calendar[1], calendar[-1], TREND), "",
         "## Werdykt: %s" % ("GO" if ok else "NO-GO"), ""]
    if ok and eu:
        L.append("Co najmniej %d transakcji, wynik po kosztach dodatni w każdej z trzech części okresu, Sharpe "
                 "w ostatnich 10 latach (%s) co najmniej 1,0 i co najmniej taki jak %s (%s), wynik roczny "
                 "z ostatnich 10 lat po odjęciu %g pkt proc. dodatni (%s), obrót miesięczny najwyżej %s." % (
                     MIN_TRADES, num(total[TEN]["sharpe"]), bench, num(spy[TEN]["sharpe"]), mk["stress"],
                     pc(total[TEN]["cagr"] - mk["stress"]), money(max_month)))
    elif ok:
        L.append("Co najmniej %d transakcji, wynik po kosztach dodatni w każdej z trzech części okresu, Sharpe "
                 "w ostatnich 10 latach (%s) co najmniej taki jak SPY (%s), obrót miesięczny najwyżej %s." % (
                     MIN_TRADES, num(total[TEN]["sharpe"]), num(spy[TEN]["sharpe"]), usd(max_month)))
    else:
        L += ["- %s%s." % (w[0].upper(), w[1:]) for w in why]
    if eu:
        L += ["", "Warunki GO (ustalone przed testem): łącznie co najmniej %d transakcji, wynik po kosztach "
              "dodatni w każdej z trzech równych części okresu, Sharpe w ostatnich 10 latach co najmniej 1,0 "
              "i co najmniej taki jak %s, wynik roczny z ostatnich 10 lat po odjęciu %g punktów procentowych "
              "(stres przeżywalności) nadal dodatni i obrót w żadnym miesiącu nie większy niż %s." % (
                  MIN_TRADES, mk["bench_long"], mk["stress"], money(MAX_MONTH))]
    else:
        L += ["", "Warunki GO (ustalone przed testem): łącznie co najmniej %d transakcji, wynik po kosztach "
              "dodatni w każdej z trzech równych części okresu, Sharpe w ostatnich 10 latach co najmniej taki "
              "jak SPY kup i trzymaj z dywidendami i obrót w żadnym miesiącu nie większy niż %s." % (
                  MIN_TRADES, usd(MAX_MONTH))]
    L += [
          "", "**Uwaga: błąd przeżywalności.** Lista spółek jest dzisiejsza. Spółki, które w tym okresie "
          "zbankrutowały, zostały przejęte albo wypadły z indeksu, nie są w teście, a te, które dziś są w indeksie, "
          "w przeszłości zwykle rosły. Dla kupowania po spadkach zawyża to wynik szczególnie mocno: test kupuje "
          "spadki tylko u spółek, które potem się podniosły i przetrwały, a pomija te, których spadek był początkiem "
          "upadku albo wypadnięcia z indeksu. Wynik trzeba traktować jako górną granicę."]
    if eu:
        L += ["", "**Uwaga: waluta i podatki.** Wynik jest w EUR. Nie uwzględnia kursu walut (przeliczenia na PLN "
              "przy wpłacie i wypłacie, ani zmian kursu w tym czasie) ani podatku od zysków. Punkt odniesienia "
              "%s jest także w EUR, bez przeliczania walut." % bench]

    L += ["", "## Wyniki (po kosztach)", ""]
    for p, a, b in [whole] + parts:
        L += ["### %s (%s do %s)" % (p, calendar[calendar.index(a) + 1], b), ""] + head(mk)
        L.append(row("**reguła**", pead.stats(trades, calendar, a, b), mk))
        L += [bench_row(pead.spy_stats(spy_rows, spy_div, a, b), mk), ""]
    L += ["Wynik %s, rocznie i obsunięcie: rachunek %s na zamknięciu każdej sesji (bez reinwestowania). Sharpe: "
          "dzienny wynik %s / %s. Transakcja należy do okresu według dnia wejścia; %s według dnia, w którym "
          "powstały." % (cur, money(BUDGET), cur, money(BUDGET), "kwoty" if eu else "dolary")]

    short = "DAX" if eu else "SPY"
    L += ["", "## Porównanie z %s" % mk["bench_cmp"], "",
          "| okres | reguła: rocznie | %s: rocznie | reguła: Sharpe | %s: Sharpe | reguła: obsunięcie | %s: obsunięcie |" % (
              short, short, short),
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for p, a, b in [whole] + parts:
        x, y = pead.stats(trades, calendar, a, b), pead.spy_stats(spy_rows, spy_div, a, b)
        L.append("| %s | %s | %s | %s | %s | -%.2f%% | -%.2f%% |" % (
            p, pc(x["cagr"]), pc(y["cagr"]), num(x["sharpe"]), num(y["sharpe"]), x["dd"], y["dd"]))

    over = sorted(m for m, v in flows.items() if v > MAX_MONTH)
    L += ["", "## Obrót miesięczny (kupno + sprzedaż)", "", "| | wartość |", "| --- | --- |",
          "| średni | %s |" % money(statistics.mean(vals)),
          "| maksymalny | %s%s |" % (money(max_month), "" if not flows else " (%s)" % max(flows, key=flows.get)),
          "| miesiące powyżej %s | %d z %d%s |" % (money(MAX_MONTH), len(over), len(flows),
                                                  "" if not over else ": " + ", ".join(over))]

    L += ["", "## Sygnały", "", "| | liczba |", "| --- | --- |"]
    L += ["| %s | %d |" % (k, v) for k, v in (sig_counts or {}).items()]
    L += ["| %s | %d |" % (k, v) for k, v in counts.items()]
    L += ["| transakcje | %d |" % len(trades)]
    for w in (SMA_EXIT, TIME_EXIT % HOLD):
        L.append("| - wyjście: %s | %d |" % (w, sum(t["why"] == w for t in trades)))
    if trades:
        L.append("| średnio sesji w pozycji | %s |" % ("%.2f" % statistics.mean(t["days"] for t in trades)).replace(".", ","))

    L += ["", "## Wrażliwość (tylko informacyjnie, nie wpływa na werdykt)", "",
          "Każda komórka: transakcje / wynik %s / rocznie / Sharpe." % cur, ""]
    variants = [("główny wariant", trades)] + [
        (lab, simulate(cands, h, x, s, mk)[0]) for lab, h, x, s in (
            ("RSI(2) < 5", HOLD, 1.0, 5.0), ("RSI(2) < 15", HOLD, 1.0, 15.0),
            ("maks. 3 sesje", 3, 1.0, RSI_MAX), ("maks. 10 sesji", 10, 1.0, RSI_MAX),
            ("koszty x0", HOLD, 0.0, RSI_MAX), ("koszty x2", HOLD, 2.0, RSI_MAX))]
    L += ["| okres | %s |" % " | ".join(v[0] for v in variants), "| --- |" + " --- |" * len(variants)]
    for p, a, b in [whole] + parts:
        cells = []
        for _, v in variants:
            s = pead.stats(v, calendar, a, b)
            cells.append("%d / %s / %s / %s" % (s["n"], money(s["usd"]), pc(s["cagr"]), num(s["sharpe"])))
        L.append("| %s | %s |" % (p, " | ".join(cells)))

    L += ["", "## Dane", ""] + list(data_lines) + ([""] if data_lines else []) + ["- %s." % x for x in notes]
    L += ["", "## Założenia i ograniczenia", "",
          "- RSI(2) Wildera z cen zamknięcia (pierwsze średnie zysków i strat to zwykła średnia 2 pierwszych zmian, "
          "potem średnia wygładzana: (poprzednia x 1 + dzisiejsza) / 2). Bez strat RSI = 100. Średnie 200 i 5 dni "
          "to zwykłe średnie z zamknięć, z dniem bieżącym.",
          "- Sygnał na zamknięciu sesji t: zamknięcie > średnia 200 dni i RSI(2) < %g. Filtr ceny (> 5 %s) na "
          "zamknięciu t (Yahoo podaje ceny po splitach; cofnięto je o splity), średni obrót (cena x wolumen) z 50 "
          "sesji do t włącznie > 5 mln %s." % (RSI_MAX, cur, cur),
          "- Wejście po cenie otwarcia t+1 (założenie: zlecenie trafia na aukcję otwarcia), wielkość pozycji na tej "
          "cenie. Wyjście na zamknięciu pierwszej sesji, w której zamknięcie jest powyżej średniej 5 dni (dzień "
          "wejścia liczy się jako pierwsza sesja), najpóźniej na zamknięciu %d. sesji. Bez stopu." % HOLD,
          "- Koszt %s na stronę (spread i poślizg), bez prowizji i podatków, gotówka bez odsetek. Całe akcje, "
          "najwyżej %s na pozycję, najwyżej %d naraz, jedna pozycja na spółkę; przy nadmiarze sygnałów najniższe "
          "RSI(2). Pozycja sprzedana na zamknięciu zwalnia miejsce dopiero od następnej sesji." % (
              mk["cost_text"], money(POSITION), MAX_POSITIONS),
          "- Ceny Yahoo bez korekty o dywidendy; dywidendy w trakcie transakcji nie są doliczane. " +
          ("DAX kup i trzymaj z indeksu dochodowego ^GDAXI (dywidendy są w indeksie), w EUR, bez przeliczania "
           "walut." if eu else "SPY kup i trzymaj z dywidendami (reinwestowanymi)."),
          "- Sharpe: dzienne zwroty, razy pierwiastek z 252, stopa wolna od ryzyka 0. Trzy części okresu mają tyle "
          "samo sesji. Warunek Sharpe porównuje wartości bez zaokrąglenia."]
    if eu:
        L += ["- Kalendarz sesji z ^GDAXI (Xetra). Wynik z dnia, w którym Xetra nie handluje, a Amsterdam tak "
              "(np. 24 i 31 grudnia), liczy się do następnej sesji Xetry.",
              "- Stres przeżywalności: od wyniku rocznego z ostatnich 10 lat odjęto %g punkty procentowe; "
              "to prosta poprawka na błąd przeżywalności, nie jego pomiar." % mk["stress"]]
    L += ["", DONE]
    return "\n".join(L) + "\n"


def data_section(uni, used, short, missing, mk=US, per_index=None):
    L = ["| | liczba |", "| --- | --- |",
         "| na liście S&P 500 | %d |" % len(uni) if mk is US else "| na listach DAX 40 i AEX 25 | %d |" % len(uni)]
    L += ["| - %s | %d |" % (k, v) for k, v in (per_index or {}).items()]
    L += ["| użyte | %d |" % len(used),
         "| za mało notowań (do %d sesji) | %d |" % (TREND, len(short)),
         "| brakuje (nie ma w pamięci podręcznej / nie pobrano) | %d |" % len(missing)]
    L += ["", "Za mało notowań: %s." % (", ".join(sorted(short)) or "brak"),
          "", "Brakujące spółki: %s." % (", ".join("%s (%s)" % (s, missing[s]) for s in sorted(missing)) or "brak")]
    return L


ERRORS = pead.ERRORS + (ReversionError,)


# ---------------------------------------------------------------- eu: the lists and the data

def parse_constituents(text):
    """A Wikipedia index page -> the tickers in the first column of the table id="constituents"
    (as written there, e.g. ADS.DE, AIR.PA, ADYEN.AS)."""
    m = re.search(r'<table[^>]*id="constituents".*?</table>', text, re.S)
    out = []
    for r in re.findall(r"<tr.*?</tr>", m.group(0), re.S) if m else []:
        cell = re.search(r"<td[^>]*>(.*?)</td>", r, re.S)
        sym = html.unescape(re.sub(r"<[^>]+>", "", cell.group(1))).strip().upper() if cell else ""
        if re.fullmatch(r"[A-Z0-9]{1,6}(\.[A-Z]{1,3})?", sym):
            out.append(sym)
    return list(dict.fromkeys(out))


def eu_symbol(ticker, suffix):
    """The Yahoo symbol on the chosen exchange: the ticker without its own suffix, plus suffix
    (AIR.PA on the DAX list -> AIR.DE; ADS -> ADS.DE; asml.as -> ASML.AS)."""
    base = ticker.strip().upper().split(".")[0]
    if not re.fullmatch(r"[A-Z0-9]{1,6}", base):
        raise ReversionError("nieznany symbol: %r" % ticker)
    return base + suffix.upper()


def stooq_symbol(sym):
    """ADS.DE -> ads.de, ASML.AS -> asml.nl (Stooq's names); None when Stooq has no such market."""
    base, dot, suf = sym.rpartition(".")
    tail = STOOQ_SUFFIX.get("." + suf.upper()) if dot else None
    return None if tail is None else base.lower() + tail


def parse_stooq(text, now, sym="?"):
    """Stooq's daily CSV (Date,Open,High,Low,Close,Volume) -> rows like gap.parse_daily (no splits, no
    dividends). Anything else (a page asking for a browser or a key): GapError."""
    lines = [x.strip() for x in (text or "").splitlines() if x.strip()]
    if not lines or not lines[0].lower().startswith("date,open,high,low,close"):
        raise gap.GapError("%s: Stooq nie zwrócił danych CSV" % sym)
    days = {}
    for line in lines[1:]:
        p = line.split(",")
        try:
            d = datetime.date.fromisoformat(p[0])
            o, h, lo, c = (float(x) for x in p[1:5])
            v = float(p[5]) if len(p) > 5 and p[5] else 0.0
        except (ValueError, IndexError):
            continue
        if min(o, h, lo, c) <= 0 or d < gap.START or d >= now.date():
            continue
        days[d] = (d, o, max(h, o, c), min(lo, o, c), c, v)
    if not days:
        raise gap.GapError("%s: Stooq nie ma notowań" % sym)
    return [days[d] for d in sorted(days)]


class EuData(object):
    """The DAX and AEX lists and Yahoo daily bars (Stooq only when Yahoo fails) through a cache folder.
    Symbols are already Yahoo symbols (ADS.DE, ^GDAXI). File names: inplay.file_name (CON.DE -> _CON.DE)."""

    def __init__(self, store, now, fetch=None, stooq=None):
        self.store, self.now = store, now
        self.fetch = fetch or gap.yahoo_fetch
        self.stooq = stooq or self._stooq
        self.source = {}

    def wiki(self, key, url):
        def load():
            req = urllib.request.Request(url, headers={"User-Agent": entry.UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        return self.store.get("%s.html" % key, load)

    @staticmethod
    def _stooq(url):
        req = urllib.request.Request(url, headers={"User-Agent": entry.UA})
        with urllib.request.urlopen(req, timeout=gap.TIMEOUT) as r:
            return r.read().decode("utf-8", "replace")

    def daily(self, sym):
        p1 = entry.ts_of(datetime.datetime.combine(gap.START, datetime.time()))
        p2 = entry.ts_of(entry.utc_now()) + 86400

        def load():
            try:
                text = self.fetch("/v8/finance/chart/%s?period1=%d&period2=%d&interval=1d&events=div%%7Csplit" % (
                    urllib.parse.quote(sym, safe=""), p1, p2))
                rows, splits, div = gap.parse_daily(text, self.now, sym)
                if rows:
                    return "#source,yahoo\n" + gap.encode(rows, splits, div)
                why = "Yahoo: brak notowań"
            except gap.GapError as e:
                why = "Yahoo: %s" % e
            st = stooq_symbol(sym)
            if st is None:
                raise gap.GapError("%s; Stooq: brak tego rynku" % why)
            try:
                rows = parse_stooq(self.stooq(STOOQ % st), self.now, sym)
            except (gap.GapError, OSError, ValueError) as e:
                raise gap.GapError("%s; Stooq: %s" % (why, e))
            return "#source,stooq\n" + gap.encode(rows, [], {})
        text = self.store.get("%s.csv" % sym, load)
        src, _, body = text.partition("\n") if text.startswith("#source,") else ("#source,yahoo", "", text)
        self.source[sym] = src.split(",", 1)[1]
        return gap.decode(body)


def eu_universe(data):
    """([(yahoo symbol, index name, ticker on the list)], notes)."""
    out, seen, notes = [], set(), []
    for name, key, url, suffix, least in EU_INDEXES:
        got = parse_constituents(data.wiki(key, url))
        if len(got) < least:
            raise ReversionError("%s: z Wikipedii tylko %d symboli" % (name, len(got)))
        moved = []
        for t in got:
            y = eu_symbol(t, suffix)
            if y != t:
                moved.append("%s -> %s" % (t, y))
            if y not in seen:
                seen.add(y)
                out.append((y, name, t))
        notes.append("%s: %d symboli (Wikipedia, lista z dnia pobrania, %s)%s" % (
            name, len(got), url, "" if not moved else "; zmienione na %s: %s" % (suffix, ", ".join(moved))))
    return out, notes


def build_eu(data, say=None, label=None):
    say, mk = say or (lambda text: None), MARKETS["eu"]
    uni, notes = eu_universe(data)
    try:
        bench_rows, _, bench_div = data.daily(EU_BENCH)
    except ERRORS as e:
        raise ReversionError("%s: %s" % (EU_BENCH, e))
    if not bench_rows:
        raise ReversionError("%s: brak notowań" % EU_BENCH)
    cands, used, short, missing, sig, first = [], set(), set(), {}, {}, None
    for i, (sym, _, _) in enumerate(uni, 1):
        if i % 20 == 0:
            say("spółki: %d z %d" % (i, len(uni)))
        try:
            rows, splits, _ = data.daily(sym)
        except ERRORS as e:
            missing[sym] = "%s" % e
            say("pominięto %s: %s" % (sym, e))
            continue
        if len(rows) <= TREND:
            short.add(sym)
            continue
        used.add(sym)
        d = rows[TREND - 1][0]
        first = d if first is None else min(first, d)
        got, c = signals(sym, rows, splits)
        cands += got
        for k, v in c.items():
            sig[k] = sig.get(k, 0) + v
    if first is None:
        raise ReversionError("żadna spółka nie ma %d sesji notowań" % TREND)
    stooq = sorted(s for s in used if data.source.get(s) == "stooq")
    notes += ["Dane: Yahoo (dzienne notowania i splity, %s jako punkt odniesienia); Stooq tylko jako zapas, "
              "użyty dla: %s" % (EU_BENCH, ", ".join(stooq) or "żadnej spółki"),
              "Pamięć podręczna osobna dla wariantu EU (repo/cache/eu-<dzień>)"]
    per = {}
    for _, name, _ in uni:
        per[name] = per.get(name, 0) + 1
    return report(cands, bench_rows, bench_div, max(first, bench_rows[0][0]), notes,
                  "Backtest powrót do średniej (RSI(2), DAX 40 + AEX 25, EUR) %s" % (label or data.now.date()),
                  data_section([u[0] for u in uni], used, short, missing, mk, per), sig, mk)


def build(data, say=None, label=None):
    say = say or (lambda text: None)
    syms = inplay.parse_sp500(data.wiki("500"))
    if len(syms) < 300:
        raise ReversionError("S&P 500: z Wikipedii tylko %d symboli" % len(syms))
    spy_rows, _, spy_div = data.daily("SPY")
    if not spy_rows:
        raise ReversionError("SPY: brak notowań")
    cands, used, short, missing, sig, first = [], set(), set(), {}, {}, None
    for i, sym in enumerate(syms, 1):
        if i % 100 == 0:
            say("spółki: %d z %d" % (i, len(syms)))
        try:
            rows, splits, _ = data.daily(sym)
        except ERRORS as e:
            missing[sym] = "%s" % e
            say("pominięto %s: %s" % (sym, e))
            continue
        if len(rows) <= TREND:
            short.add(sym)
            continue
        used.add(sym)
        d = rows[TREND - 1][0]
        first = d if first is None else min(first, d)
        got, c = signals(sym, rows, splits)
        cands += got
        for k, v in c.items():
            sig[k] = sig.get(k, 0) + v
    if first is None:
        raise ReversionError("żadna spółka nie ma %d sesji notowań" % TREND)
    notes = ["S&P 500: %d symboli (Wikipedia, lista z dnia pobrania)" % len(syms),
             "Dane: Yahoo (dzienne notowania i splity; dywidendy SPY); pamięć podręczna wspólna z "
             "backtest_gap.py i backtest_pead.py"]
    return report(cands, spy_rows, spy_div, max(first, spy_rows[0][0]), notes,
                  "Backtest powrót do średniej (RSI(2), S&P 500) %s" % (label or data.now.date()),
                  data_section(syms, used, short, missing), sig)


def newest_cache(cache, prefix="gap"):
    """The day of the newest <cache>/<prefix>-YYYY-MM-DD folder (gap: the same as gap.newest_cache)."""
    if prefix == "gap":
        return gap.newest_cache(cache)
    days = sorted(n[len(prefix) + 1:] for n in (os.listdir(cache) if os.path.isdir(cache) else [])
                  if n.startswith(prefix + "-") and os.path.isdir(os.path.join(cache, n)))
    if not days:
        raise gap.GapError("brak folderu %s-RRRR-MM-DD w %s" % (prefix, cache))
    return days[-1]


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    now = entry.to_eastern(entry.utc_now())
    ap = argparse.ArgumentParser(description="Backtest: RSI(2) mean reversion in an uptrend (S&P 500).")
    ap.add_argument("--save", nargs="?", const=now.date().isoformat(), metavar="YYYY-MM-DD",
                    help="also write journal/raport/backtest-reversion-<date>.md (eu: backtest-reversion-eu-"
                         "<date>.md; default: today)")
    ap.add_argument("--market", choices=sorted(MARKETS), default="us",
                    help="us (default: S&P 500, the main variant) or eu (DAX 40 + AEX 25 in EUR)")
    ap.add_argument("--root", default=paper_bot.PROJECT, help="folder that holds journal/")
    ap.add_argument("--cache", default=os.path.join(paper_bot.PROJECT, "repo", "cache"))
    ap.add_argument("--offline", action="store_true",
                    help="only the files in the cache folder, never the network (missing stocks are skipped)")
    ap.add_argument("--day", metavar="YYYY-MM-DD",
                    help="cache folder gap-<day> (eu: eu-<day>); default: the newest such folder (today when "
                         "there is none)")
    a = ap.parse_args(argv)
    mk = MARKETS[a.market]
    try:
        if a.save:
            paper_bot.review.parse_date(a.save, "--save")
        if a.day:
            paper_bot.review.parse_date(a.day, "--day")
        try:
            day = a.day or newest_cache(a.cache, mk["prefix"])
        except gap.GapError:
            if a.offline:
                raise
            day = now.date().isoformat()
        folder = os.path.join(a.cache, "%s-%s" % (mk["prefix"], day))
        if a.offline and not os.path.isdir(folder):
            raise ReversionError("nie ma folderu %s" % folder)
        say = lambda text: print(text, file=sys.stderr, flush=True)  # noqa: E731
        say("dane: %s%s" % (folder, " (bez internetu)" if a.offline else ""))
        store = inplay.Store(folder, not a.offline, say)
        if mk is US:
            text = build(gap.Data(store, now), say, a.save or now.date().isoformat())
        else:
            text = build_eu(EuData(store, now), say, a.save or now.date().isoformat())
        if a.save:
            out = os.path.join(a.root, "journal", "raport")
            os.makedirs(out, exist_ok=True)
            with open(os.path.join(out, mk["file"] % a.save), "w", encoding="utf-8",
                      newline="\n") as fh:
                fh.write(text)
        print(text)
        return 0
    except (ReversionError, pead.PeadError, gap.GapError, inplay.InplayError, paper_bot.BotError,
            entry.EntryError, paper_bot.review.ReviewError, OSError) as e:
        print("backtest_reversion.py: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
