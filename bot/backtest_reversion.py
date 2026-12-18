#!/usr/bin/env python3
"""Backtest: mean reversion with RSI(2) in an uptrend (S&P 500). Standard library only.

    python bot/backtest_reversion.py                       # the report, to the screen
    python bot/backtest_reversion.py --save                # also journal/raport/backtest-reversion-<today>.md
    python bot/backtest_reversion.py --save --offline      # only the cache folder, no network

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

Daily bars come from backtest_gap.py's cache (repo/cache/gap-<day>, the newest one by default), the same
functions as backtest_pead.py. Nothing of the bot is changed: it only reads Yahoo and Wikipedia.
"""

import argparse
import os
import statistics
import sys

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


def trade(c, hold=HOLD, cost_x=1.0):
    """One trade in dollars, or a reason string (the data ends first, or $1250 does not buy one share)."""
    k, why = exit_index(c["after"], hold)
    if k is None:
        return "dane kończą się przed wyjściem"
    cost = COST * cost_x
    shares = int(POSITION // (c["raw"] * (1 + cost)))
    if shares < 1:
        return "1250 $ nie starcza na 1 akcję"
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


def simulate(cands, hold=HOLD, cost_x=1.0, threshold=RSI_MAX):
    """(trades, counts): RSI(2) < threshold, at most MAX_POSITIONS at once, the lowest RSI(2) first, one
    position a stock. A position sold at a close still holds its place at that day's open."""
    mine = [c for c in cands if c["rsi"] < threshold]
    by_day = {}
    for c in mine:
        by_day.setdefault(c["date"], []).append(c)
    trades, held = [], []
    counts = {"sygnały (RSI(2) < %g)" % threshold: len(mine), "brak miejsca": 0, "spółka już w portfelu": 0,
              "dane kończą się przed wyjściem": 0, "1250 $ nie starcza na 1 akcję": 0}
    for d in sorted(by_day):
        held = [t for t in held if t["exit"] >= d]
        for c in sorted(by_day[d], key=lambda x: (x["rsi"], x["sym"])):
            if len(held) >= MAX_POSITIONS:
                counts["brak miejsca"] += 1
                continue
            if any(t["sym"] == c["sym"] for t in held):
                counts["spółka już w portfelu"] += 1
                continue
            t = trade(c, hold, cost_x)
            if isinstance(t, str):
                counts[t] += 1
                continue
            held.append(t)
            trades.append(t)
    return trades, counts


# ---------------------------------------------------------------- the report

def verdict(n, parts, spy, max_month):
    """(GO?, [reasons against]); Sharpe of the last 10 years at least as good as SPY's (>=)."""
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
        why.append("Sharpe w ostatnich 10 latach %s jest niższy niż SPY %s" % (num(a), num(b)))
    if max_month > MAX_MONTH:
        why.append("obrót w jednym z miesięcy %s przekracza %s" % (usd(max_month), usd(MAX_MONTH)))
    return not why, why


def report(cands, spy_rows, spy_div, first, notes, title, data_lines=(), sig_counts=None):
    """first: the first session a signal can come on (200 sessions of history)."""
    calendar = [r[0] for r in spy_rows if r[0] >= first]
    before = [r[0] for r in spy_rows if r[0] < first]
    if before:
        calendar = [before[-1]] + calendar          # the session before, as the start of the curve
    if len(calendar) < 4:
        raise ReversionError("SPY: za mało danych od %s" % first)
    trades, counts = simulate(cands)
    parts = pead.periods(calendar)
    whole = (WHOLE, calendar[0], calendar[-1])
    total = {p: pead.stats(trades, calendar, a, b) for p, a, b in parts}
    spy = {p: pead.spy_stats(spy_rows, spy_div, a, b) for p, a, b in parts}
    flows = pead.turnover(trades, calendar[1], calendar[-1])
    vals = list(flows.values()) or [0.0]
    max_month = max(vals)
    ok, why = verdict(len(trades), total, spy, max_month)

    L = ["# %s" % title, "",
         "Pytanie: czy kupno akcji w trendzie wzrostowym (zamknięcie nad średnią %d dni) po krótkim spadku "
         "(RSI(2) poniżej %g) na otwarciu następnej sesji i sprzedaż po odbiciu (zamknięcie nad średnią %d dni, "
         "najpóźniej po %d sesjach) daje lepszy wynik niż SPY? Spółki z dzisiejszej listy S&P 500, dzienne "
         "notowania z Yahoo. Okres danych: %s do %s (od pierwszej sesji z %d sesjami historii). Tylko papier, "
         "bot i limity bez zmian." % (TREND, RSI_MAX, FAST, HOLD, calendar[1], calendar[-1], TREND), "",
         "## Werdykt: %s" % ("GO" if ok else "NO-GO"), ""]
    if ok:
        L.append("Co najmniej %d transakcji, wynik po kosztach dodatni w każdej z trzech części okresu, Sharpe "
                 "w ostatnich 10 latach (%s) co najmniej taki jak SPY (%s), obrót miesięczny najwyżej %s." % (
                     MIN_TRADES, num(total[TEN]["sharpe"]), num(spy[TEN]["sharpe"]), usd(max_month)))
    else:
        L += ["- %s%s." % (w[0].upper(), w[1:]) for w in why]
    L += ["", "Warunki GO (ustalone przed testem): łącznie co najmniej %d transakcji, wynik po kosztach dodatni "
          "w każdej z trzech równych części okresu, Sharpe w ostatnich 10 latach co najmniej taki jak SPY kup "
          "i trzymaj z dywidendami i obrót w żadnym miesiącu nie większy niż %s." % (MIN_TRADES, usd(MAX_MONTH)),
          "", "**Uwaga: błąd przeżywalności.** Lista spółek jest dzisiejsza. Spółki, które w tym okresie "
          "zbankrutowały, zostały przejęte albo wypadły z indeksu, nie są w teście, a te, które dziś są w indeksie, "
          "w przeszłości zwykle rosły. Dla kupowania po spadkach zawyża to wynik szczególnie mocno: test kupuje "
          "spadki tylko u spółek, które potem się podniosły i przetrwały, a pomija te, których spadek był początkiem "
          "upadku albo wypadnięcia z indeksu. Wynik trzeba traktować jako górną granicę."]

    L += ["", "## Wyniki (po kosztach)", ""]
    for p, a, b in [whole] + parts:
        L += ["### %s (%s do %s)" % (p, calendar[calendar.index(a) + 1], b), ""] + pead.HEAD
        L.append(pead.row("**reguła**", pead.stats(trades, calendar, a, b)))
        L += [pead.spy_row(pead.spy_stats(spy_rows, spy_div, a, b)), ""]
    L += ["Wynik $, rocznie i obsunięcie: rachunek %s na zamknięciu każdej sesji (bez reinwestowania). Sharpe: "
          "dzienny wynik $ / %s. Transakcja należy do okresu według dnia wejścia; dolary według dnia, w którym "
          "powstały." % (usd(BUDGET), usd(BUDGET))]

    L += ["", "## Porównanie z SPY kup i trzymaj (z dywidendami)", "",
          "| okres | reguła: rocznie | SPY: rocznie | reguła: Sharpe | SPY: Sharpe | reguła: obsunięcie | SPY: obsunięcie |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for p, a, b in [whole] + parts:
        x, y = pead.stats(trades, calendar, a, b), pead.spy_stats(spy_rows, spy_div, a, b)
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
    for w in (SMA_EXIT, TIME_EXIT % HOLD):
        L.append("| - wyjście: %s | %d |" % (w, sum(t["why"] == w for t in trades)))
    if trades:
        L.append("| średnio sesji w pozycji | %s |" % ("%.2f" % statistics.mean(t["days"] for t in trades)).replace(".", ","))

    L += ["", "## Wrażliwość (tylko informacyjnie, nie wpływa na werdykt)", "",
          "Każda komórka: transakcje / wynik $ / rocznie / Sharpe.", ""]
    variants = [("główny wariant", trades)] + [
        (lab, simulate(cands, h, x, s)[0]) for lab, h, x, s in (
            ("RSI(2) < 5", HOLD, 1.0, 5.0), ("RSI(2) < 15", HOLD, 1.0, 15.0),
            ("maks. 3 sesje", 3, 1.0, RSI_MAX), ("maks. 10 sesji", 10, 1.0, RSI_MAX),
            ("koszty x0", HOLD, 0.0, RSI_MAX), ("koszty x2", HOLD, 2.0, RSI_MAX))]
    L += ["| okres | %s |" % " | ".join(v[0] for v in variants), "| --- |" + " --- |" * len(variants)]
    for p, a, b in [whole] + parts:
        cells = []
        for _, v in variants:
            s = pead.stats(v, calendar, a, b)
            cells.append("%d / %s / %s / %s" % (s["n"], usd(s["usd"]), pc(s["cagr"]), num(s["sharpe"])))
        L.append("| %s | %s |" % (p, " | ".join(cells)))

    L += ["", "## Dane", ""] + list(data_lines) + ([""] if data_lines else []) + ["- %s." % x for x in notes]
    L += ["", "## Założenia i ograniczenia", "",
          "- RSI(2) Wildera z cen zamknięcia (pierwsze średnie zysków i strat to zwykła średnia 2 pierwszych zmian, "
          "potem średnia wygładzana: (poprzednia x 1 + dzisiejsza) / 2). Bez strat RSI = 100. Średnie 200 i 5 dni "
          "to zwykłe średnie z zamknięć, z dniem bieżącym.",
          "- Sygnał na zamknięciu sesji t: zamknięcie > średnia 200 dni i RSI(2) < %g. Filtr ceny (> 5 $) na "
          "zamknięciu t (Yahoo podaje ceny po splitach; cofnięto je o splity), średni obrót (cena x wolumen) z 50 "
          "sesji do t włącznie > 5 mln $." % RSI_MAX,
          "- Wejście po cenie otwarcia t+1 (założenie: zlecenie trafia na aukcję otwarcia), wielkość pozycji na tej "
          "cenie. Wyjście na zamknięciu pierwszej sesji, w której zamknięcie jest powyżej średniej 5 dni (dzień "
          "wejścia liczy się jako pierwsza sesja), najpóźniej na zamknięciu %d. sesji. Bez stopu." % HOLD,
          "- Koszt 0,05%% na stronę (spread i poślizg), bez prowizji i podatków, gotówka bez odsetek. Całe akcje, "
          "najwyżej %s na pozycję, najwyżej %d naraz, jedna pozycja na spółkę; przy nadmiarze sygnałów najniższe "
          "RSI(2). Pozycja sprzedana na zamknięciu zwalnia miejsce dopiero od następnej sesji." % (
              usd(POSITION), MAX_POSITIONS),
          "- Ceny Yahoo bez korekty o dywidendy; dywidendy w trakcie transakcji nie są doliczane. "
          "SPY kup i trzymaj z dywidendami (reinwestowanymi).",
          "- Sharpe: dzienne zwroty, razy pierwiastek z 252, stopa wolna od ryzyka 0. Trzy części okresu mają tyle "
          "samo sesji. Warunek Sharpe porównuje wartości bez zaokrąglenia.",
          "", DONE]
    return "\n".join(L) + "\n"


def data_section(uni, used, short, missing):
    L = ["| | liczba |", "| --- | --- |",
         "| na liście S&P 500 | %d |" % len(uni), "| użyte | %d |" % len(used),
         "| za mało notowań (do %d sesji) | %d |" % (TREND, len(short)),
         "| brakuje (nie ma w pamięci podręcznej / nie pobrano) | %d |" % len(missing)]
    L += ["", "Za mało notowań: %s." % (", ".join(sorted(short)) or "brak"),
          "", "Brakujące spółki: %s." % (", ".join("%s (%s)" % (s, missing[s]) for s in sorted(missing)) or "brak")]
    return L


ERRORS = pead.ERRORS + (ReversionError,)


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


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    now = entry.to_eastern(entry.utc_now())
    ap = argparse.ArgumentParser(description="Backtest: RSI(2) mean reversion in an uptrend (S&P 500).")
    ap.add_argument("--save", nargs="?", const=now.date().isoformat(), metavar="YYYY-MM-DD",
                    help="also write journal/raport/backtest-reversion-<date>.md (default: today)")
    ap.add_argument("--root", default=paper_bot.PROJECT, help="folder that holds journal/")
    ap.add_argument("--cache", default=os.path.join(paper_bot.PROJECT, "repo", "cache"))
    ap.add_argument("--offline", action="store_true",
                    help="only the files in the cache folder, never the network (missing stocks are skipped)")
    ap.add_argument("--day", metavar="YYYY-MM-DD",
                    help="cache folder gap-<day>; default: the newest gap-* folder (today when there is none)")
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
            raise ReversionError("nie ma folderu %s" % folder)
        say = lambda text: print(text, file=sys.stderr, flush=True)  # noqa: E731
        say("dane: %s%s" % (folder, " (bez internetu)" if a.offline else ""))
        store = inplay.Store(folder, not a.offline, say)
        text = build(gap.Data(store, now), say, a.save or now.date().isoformat())
        if a.save:
            out = os.path.join(a.root, "journal", "raport")
            os.makedirs(out, exist_ok=True)
            with open(os.path.join(out, "backtest-reversion-%s.md" % a.save), "w", encoding="utf-8",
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
