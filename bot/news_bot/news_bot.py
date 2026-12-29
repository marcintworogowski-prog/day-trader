#!/usr/bin/env python3
"""News-bot: TYLKO PAPIER. Nie łączy się z brokerem, nie potrzebuje kluczy ani sekretów.

    python bot/news_bot/news_bot.py                                    # jeden krok (zapis)
    python bot/news_bot/news_bot.py --dry-run                          # jeden krok, bez zapisu
    python bot/news_bot/news_bot.py --dry-run --now "2026-12-18 11:00" # krok w danym czasie NY
    python bot/news_bot/news_bot.py --replay 2026-12-18                # cała sesja co 15 min, bez zapisu
    python bot/news_bot/news_bot.py --scheduled [--commit]             # jeden krok, tylko w sesji NYSE
    python bot/news_bot/news_bot.py --loop --commit                    # pętla (GitHub Actions): krok co 15 min
    python bot/news_bot/news_bot.py --loop --dry-run --now "2026-12-24 12:15"  # próba pętli bez czekania, na kopii

Pętla: start do 90 min przed otwarciem czeka na otwarcie; w sesji krok co 15 min
(pełny kwadrans + 40 s), po każdym commit i push; po zamknięciu krok końcowy z raportem
dnia i koniec. Sama kończy się najpóźniej po 340 min, dalej przejmuje następny start
z kolejki. Nowy start nie robi kroku, gdy ostatni był mniej niż 10 min temu.

Krok: (1) wyjścia otwartych pozycji (stop / cel / maks. 5 sesji) na świecach 15m,
(2) wiadomości z RSS -> mapa domina (bot/news_map.json) -> spółki z kierunkiem,
(3) dla każdej: trend 1d (zamknięcie vs SMA50), formacja 1h (TA-Lib CDL),
potwierdzenie 15m; wejście tylko gdy wszystkie cztery są zgodne,
(4) kontekst rynku (SPY, ^VIX, CL=F, GC=F, DX-Y.NYB, tylko do odczytu),
(5) dziennik journal/news-bot/trades.csv, otwarte pozycje w state.json, log dnia
i raport dnia (po zamknięciu sesji raport końcowy),
(6) wszystkie dopasowane nagłówki z decyzją: journal/news-bot/naglowki/RRRR-MM-DD.csv
(tylko zapis, bez wpływu na decyzje; błąd zapisu trafia do logu i nic nie zatrzymuje).

Wejście po zamknięciu świecy potwierdzenia 15m; stop za tą świecą (1 cent za
minimum przy kupnie, za maksimum przy krótkiej), cel 2R. Koszt 0,05% na stronę
jako poślizg w cenie wykonania. Stop i cel sprawdzane na maks./min. kolejnych
świec 15m; gdy w jednej świecy padłby i stop, i cel, liczy się stop. Luka
otwarcia za stopem albo celem: wykonanie po cenie otwarcia.
"""

import argparse
import contextlib
import csv
import datetime
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.parse
from decimal import Decimal, ROUND_CEILING, ROUND_DOWN, ROUND_FLOOR

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
PROJECT = os.path.dirname(BOT)
sys.path.insert(0, HERE)
import candles  # noqa: E402
import domino   # noqa: E402
import feeds    # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "newsbot_entry", os.path.join(PROJECT, ".claude", "skills", "trader-entry", "entry.py"))
entry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(entry)

LIMITS = os.path.join(HERE, "limits.json")
MAP = os.path.join(BOT, "news_map.json")
JOURNAL_DIR = os.path.join(PROJECT, "journal", "news-bot")
COLUMNS = ["czas", "spolka", "kierunek", "naglowek", "zrodlo", "formacja_1h", "potwierdzenie_15m",
           "trend_1d", "wejscie", "stop", "cel", "ilosc", "wyjscie", "czas_wyjscia", "powod_wyjscia",
           "wynik_usd", "wynik_pct"]
HEADLINE_COLUMNS = ["czas_et", "spolka", "regula", "kierunek", "naglowek", "zrodlo", "decyzja"]
BOTH_WAYS = "wiadomości w obie strony"
SIDE = {"up": "kupno", "down": "sprzedaż krótka"}
DIR_OF_SIDE = {v: k for k, v in SIDE.items()}
INTERVAL_SEC = {"15m": 900, "1h": 3600}
RANGES = {"15m": "1mo", "1h": "3mo", "1d": "1y"}
CENT = Decimal("0.01")
STEP_OFFSET = 40          # sekund po pełnych 15 minutach
STEP_SEC = 15 * 60        # odstęp kroków pętli
LOOP_MINUTES = 340        # pętla kończy się sama (limit zadania w workflow: 350 min)
WAIT_OPEN_MINUTES = 90    # tyle najwyżej start czeka na otwarcie
MIN_GAP_MINUTES = 10      # nowy start nie dubluje kroku młodszego niż to


class BotError(Exception):
    pass


class PushError(BotError):
    """Krok zapisany lokalnie, ale commit nie trafił na GitHuba."""


# ---------------------------------------------------------------- limity

def read_limits(path=LIMITS):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            cfg = json.load(fh)
    except (OSError, ValueError) as e:
        raise BotError("nie mogę odczytać %s: %s" % (path, e))
    if not isinstance(cfg, dict) or cfg.get("paper") is not True:
        raise BotError("%s: \"paper\" musi być true (news-bot jest tylko papierowy)" % path)
    for k in ("budget_usd", "max_positions", "position_usd", "cost_pct_per_side", "reward_risk", "max_sessions"):
        if not isinstance(cfg.get(k), (int, float)) or cfg[k] < 0:
            raise BotError("%s: brak albo zła wartość %r" % (path, k))
    if cfg["position_usd"] * cfg["max_positions"] > cfg["budget_usd"] + 1e-9:
        raise BotError("%s: max_positions x position_usd przekracza budget_usd" % path)
    return cfg


def entry_window(cfg, day):
    sess = entry.session(day)
    if not sess:
        return None
    lo = entry.parse_hhmm(cfg.get("no_entries_before", "09:45"), "no_entries_before")
    hi = entry.parse_hhmm(cfg.get("no_entries_after", "15:30"), "no_entries_after")
    return lo, min(hi, sess[1])


def check_entry(cfg, open_rows, today_symbols, sym, direction, entry_px, stop, target, now_et):
    """(True, "") albo (False, powód). Wszystkie limity przed wejściem."""
    if cfg.get("paper") is not True:
        return False, "paper musi być true"
    if direction not in ("up", "down"):
        return False, "brak kierunku"
    if direction == "down" and not cfg.get("allow_short", False):
        return False, "sprzedaż krótka wyłączona (allow_short)"
    if len(open_rows) >= int(cfg["max_positions"]):
        return False, "maks. %d otwartych pozycji" % cfg["max_positions"]
    if any(r["spolka"] == sym for r in open_rows):
        return False, "%s już otwarta" % sym
    if cfg.get("one_trade_per_ticker_per_day", True) and sym in today_symbols:
        return False, "%s już była dziś" % sym
    committed = sum(float(r["wejscie"]) * float(r["ilosc"]) for r in open_rows)
    if cfg["budget_usd"] - committed < cfg["position_usd"] - 0.01:
        return False, "brak wolnego budżetu (zajęte %.2f z %.2f $)" % (committed, cfg["budget_usd"])
    win = entry_window(cfg, now_et.date())
    if not win:
        return False, "brak sesji"
    if not win[0] <= now_et.time() <= win[1]:
        return False, "poza oknem wejść %s-%s" % (entry.hm(win[0]), entry.hm(win[1]))
    e, s, t = float(entry_px), float(stop), float(target)
    if direction == "up" and not (s < e < t):
        return False, "kupno wymaga stop < wejście < cel"
    if direction == "down" and not (t < e < s):
        return False, "krótka wymaga cel < wejście < stop"
    risk = abs(e - s)
    if risk / e * 100 < float(cfg.get("min_stop_pct", 0)):
        return False, "stop za blisko (%.3f%% < %.3f%%)" % (risk / e * 100, cfg.get("min_stop_pct", 0))
    if abs(t - e) / risk < float(cfg["reward_risk"]) - 1e-6:
        return False, "zysk do ryzyka poniżej %.1f" % cfg["reward_risk"]
    return True, ""


# ---------------------------------------------------------------- ceny

def _d(x):
    return Decimal(repr(float(x)))


def fill(price, direction, opening, cfg):
    """Cena wykonania z kosztem na niekorzyść, zaokrąglona do centa na niekorzyść.
    Kupno przy otwarciu długiej i zamknięciu krótkiej, sprzedaż w pozostałych."""
    c = _d(cfg["cost_pct_per_side"]) / 100
    buy = (direction == "up") == opening
    if buy:
        return (_d(price) * (1 + c)).quantize(CENT, rounding=ROUND_CEILING)
    return (_d(price) * (1 - c)).quantize(CENT, rounding=ROUND_FLOOR)


def plan(direction, entry_px, bar, cfg):
    """(stop, cel) za świecą wejścia 15m, cel = reward_risk x ryzyko."""
    off = _d(cfg.get("stop_offset_usd", 0.01))
    e = _d(entry_px)
    rr = _d(cfg["reward_risk"])
    if direction == "up":
        stop = (_d(bar["l"]) - off).quantize(CENT, rounding=ROUND_FLOOR)
        target = (e + (e - stop) * rr).quantize(CENT, rounding=ROUND_CEILING)
    else:
        stop = (_d(bar["h"]) + off).quantize(CENT, rounding=ROUND_CEILING)
        target = (e - (stop - e) * rr).quantize(CENT, rounding=ROUND_FLOOR)
    return stop, target


def quantity(entry_px, cfg):
    q = _d(cfg["position_usd"]) / _d(entry_px)
    if cfg.get("fractional", True):
        step = Decimal(1).scaleb(-int(cfg.get("qty_decimals", 4)))
        return q.quantize(step, rounding=ROUND_DOWN)
    return q.quantize(Decimal(1), rounding=ROUND_DOWN)


def pnl(direction, entry_px, exit_px, qty):
    e, x, q = _d(entry_px), _d(exit_px), _d(qty)
    usd = (x - e) * q if direction == "up" else (e - x) * q
    pct = usd / (e * q) * 100 if e * q else Decimal(0)
    return usd.quantize(CENT), pct.quantize(CENT)


def nth_session(day, n):
    """N-ta sesja licząc `day` jako pierwszą (day musi być sesją)."""
    d, count = day, 0
    for _ in range(60):
        if entry.session(d):
            count += 1
            if count >= n:
                return d
        d += datetime.timedelta(days=1)
    raise BotError("kalendarz NYSE nie sięga tak daleko (%s + %d sesji)" % (day, n))


def session_close_utc(day):
    sess = entry.session(day)
    return entry.eastern_to_utc(datetime.datetime.combine(day, sess[1]))


def walk_exit(row, bars, now_utc, cfg):
    """Pierwsze wyjście z kolejnych świec 15m po wejściu: (cena surowa, powód, czas ET) albo None.
    bars: zakończone świece 15m, rosnąco. Maks. sesji: zamknięcie po ostatniej świecy,
    gdy do końca ostatniej sesji zostało 15 min albo mniej."""
    direction = DIR_OF_SIDE[row["kierunek"]]
    stop, target = float(row["stop"]), float(row["cel"])
    start = datetime.datetime.strptime(row["czas"], "%Y-%m-%d %H:%M")
    last_day = nth_session(start.date(), int(cfg["max_sessions"]))
    last = None
    for b in bars:
        et = entry.to_eastern(entry.utc_of(b["t"]))
        if et < start or et.date() > last_day:
            continue
        stamp = et + datetime.timedelta(seconds=INTERVAL_SEC["15m"])
        when = stamp.strftime("%Y-%m-%d %H:%M")
        if direction == "up":
            if b["o"] <= stop:
                return b["o"], "stop (luka)", when
            if b["l"] <= stop:
                return stop, "stop", when
            if b["o"] >= target:
                return b["o"], "cel (luka)", when
            if b["h"] >= target:
                return target, "cel", when
        else:
            if b["o"] >= stop:
                return b["o"], "stop (luka)", when
            if b["h"] >= stop:
                return stop, "stop", when
            if b["o"] <= target:
                return b["o"], "cel (luka)", when
            if b["l"] <= target:
                return target, "cel", when
        last = (b, when)
    close = session_close_utc(last_day)
    if last and now_utc >= close - datetime.timedelta(minutes=15):
        return last[0]["c"], "maks. %d sesji" % cfg["max_sessions"], last[1]
    return None


# ---------------------------------------------------------------- dane rynkowe

def chart_path(sym, interval):
    """Ścieżka Yahoo v8. Akcja z kropką (BRK.B) dostaje myślnik; indeksy (^VIX), kontrakty
    (CL=F) i DX-Y.NYB zostają jak są."""
    y = sym.upper()
    if y.replace(".", "").isalnum():
        y = y.replace(".", "-")
    return "/v8/finance/chart/%s?range=%s&interval=%s" % (urllib.parse.quote(y, safe="-.="), RANGES[interval], interval)


class Market:
    """Świece z Yahoo (raz na proces), przycięte do tych zakończonych przed `now`."""

    def __init__(self, get=None):
        self.get = get or entry.yahoo_get
        self.cache = {}
        self.errors = []

    def raw(self, sym, interval):
        key = (sym, interval)
        if key not in self.cache:
            path = chart_path(sym, interval)
            try:
                ch = entry.parse_chart(self.get(path), sym)
                self.cache[key] = ch["bars"]
            except entry.EntryError as e:
                self.errors.append("%s %s: %s" % (sym, interval, e))
                self.cache[key] = None
        return self.cache[key]

    def bars(self, sym, interval, now_utc):
        bars = self.raw(sym, interval)
        if bars is None:
            return None
        return completed(bars, interval, now_utc)


def completed(bars, interval, now_utc):
    """Świece zakończone do `now_utc`, tylko z sesji regularnej (1d: dni przed dzisiejszym)."""
    today = entry.to_eastern(now_utc).date()
    now_ts = entry.ts_of(now_utc)
    out = []
    for b in bars:
        et = entry.to_eastern(entry.utc_of(b["t"]))
        if interval == "1d":
            if et.date() < today:
                out.append(b)
            continue
        sess = entry.session(et.date())
        if not sess or not sess[0] <= et.time() < sess[1]:
            continue
        end = min(b["t"] + INTERVAL_SEC[interval], entry.ts_of(session_close_utc(et.date())))
        if end <= now_ts:
            out.append(b)
    return out


def context_line(market, symbols, now_utc):
    """Kontekst rynku (tylko do odczytu): ostatnia zakończona świeca 15m wobec zamknięcia dnia poprzedniego."""
    parts = []
    for sym in symbols:
        day = market.bars(sym, "1d", now_utc)
        intra = market.bars(sym, "15m", now_utc)
        if not day:
            parts.append("%s ?" % sym)
            continue
        prev = day[-1]["c"]
        last = intra[-1]["c"] if intra else prev
        parts.append("%s %.2f (%+.2f%%)" % (sym, last, (last / prev - 1) * 100 if prev else 0))
    return ", ".join(parts)


# ---------------------------------------------------------------- dziennik

def journal_path(root=JOURNAL_DIR):
    return os.path.join(root, "trades.csv")


def read_journal(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return [dict(r) for r in csv.DictReader(fh)]


def write_journal(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in COLUMNS})
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(buf.getvalue())


def is_open(row):
    return not row.get("wyjscie")


# ---------------------------------------------------------------- krok

def evaluate(sym, news, market, now_utc, cfg):
    """Wszystkie sygnały jednej spółki -> słownik do wypisania i do decyzji."""
    res = {"spolka": sym, "news": news["direction"], "naglowek": news["item"]["title"],
           "zrodlo": news["item"]["source"], "regula": news["rule"], "decyzja": None}
    d1 = market.bars(sym, "1d", now_utc)
    h1 = market.bars(sym, "1h", now_utc)
    m15 = market.bars(sym, "15m", now_utc)
    if not d1 or not h1 or not m15:
        res["powod"] = "brak świec z Yahoo"
        return res
    res["trend"], res["trend_txt"] = candles.trend(d1, int(cfg.get("sma_days", 50)))
    found = candles.patterns(h1, int(cfg.get("pattern_lookback_1h", 2)))
    res["formacja"], res["formacja_txt"] = candles.pattern_direction(found)
    today = entry.to_eastern(now_utc).date()
    last = m15[-1]
    if entry.to_eastern(entry.utc_of(last["t"])).date() != today or \
            entry.ts_of(now_utc) - (last["t"] + INTERVAL_SEC["15m"]) > INTERVAL_SEC["15m"]:
        res["potw"], res["potw_txt"] = None, "brak świeżej świecy 15m"
    else:
        res["potw"], res["potw_txt"] = candles.confirm_15m(m15)
    res["bar"] = last
    res["decyzja"] = candles.aligned(res["news"], res["trend"], res["formacja"], res["potw"])
    if not res["decyzja"]:
        res["powod"] = "niezgodne: wiad. %s, trend %s, 1h %s, 15m %s" % tuple(
            x or "-" for x in (res["news"], res["trend"], res["formacja"], res["potw"]))
    return res


def step(rows, now_utc, cfg, dmap, market, newsfeed, log, trace=None):
    """Jeden krok na liście wierszy dziennika (zmienia ją w miejscu). Zwraca listę ocen kandydatów.
    trace: słownik, do którego krok tylko dopisuje, dlaczego pominął spółki ("*" = wszystkie)."""
    trace = {} if trace is None else trace
    now_et = entry.to_eastern(now_utc)
    day = now_et.date()
    if not entry.session(day):
        log("brak sesji (%s)" % (entry.trading_day(day)[1] or "zamknięte"))
        return []

    # 1) wyjścia
    for r in rows:
        if not is_open(r):
            continue
        bars = market.bars(r["spolka"], "15m", now_utc)
        if bars is None:
            log("%s: brak świec do sprawdzenia wyjścia" % r["spolka"])
            continue
        hit = walk_exit(r, bars, now_utc, cfg)
        if hit:
            raw, why, when = hit
            direction = DIR_OF_SIDE[r["kierunek"]]
            px = fill(raw, direction, False, cfg)
            usd, pct = pnl(direction, r["wejscie"], px, r["ilosc"])
            r.update(wyjscie=str(px), czas_wyjscia=when, powod_wyjscia=why, wynik_usd=str(usd), wynik_pct=str(pct))
            log("WYJŚCIE %s %s po %s (%s): %+.2f $ (%+.2f%%)" % (r["spolka"], r["kierunek"], px, why, usd, pct))

    # 2) wejścia
    win = entry_window(cfg, day)
    open_rows = [r for r in rows if is_open(r)]
    if not (win and win[0] <= now_et.time() <= win[1]):
        log("poza oknem wejść; otwarte: %d" % len(open_rows))
        trace["*"] = "inny powód: poza oknem wejść"
        return []
    if len(open_rows) >= int(cfg["max_positions"]):
        log("komplet pozycji (%d), bez nowych wejść" % len(open_rows))
        trace["*"] = "limit: maks. %d otwartych pozycji" % cfg["max_positions"]
        return []
    items = newsfeed.window(entry.ts_of(now_utc), float(cfg.get("news_max_age_hours", 6)))
    dirs = domino.news_directions(items, dmap)
    for sym, v in sorted(dirs.items()):
        if v["conflict"]:
            log("%s: wiadomości w obie strony, pomijam" % sym)
            trace[sym] = BOTH_WAYS
    cands = sorted(((s, v) for s, v in dirs.items() if not v["conflict"]),
                   key=lambda sv: -(sv[1]["item"].get("time_ts") or 0))
    today_syms = {r["spolka"] for r in rows if r["czas"].startswith(day.isoformat())}
    results = []
    for sym, news in cands:
        if any(r["spolka"] == sym for r in rows if is_open(r)):
            trace[sym] = "limit: %s już otwarta" % sym
            continue
        res = evaluate(sym, news, market, now_utc, cfg)
        results.append(res)
        if not res["decyzja"]:
            continue
        direction = res["decyzja"]
        bar = res["bar"]
        px = fill(bar["c"], direction, True, cfg)
        stop, target = plan(direction, px, bar, cfg)
        open_rows = [r for r in rows if is_open(r)]
        qty = quantity(px, cfg)
        ok, why = check_entry(cfg, open_rows, today_syms, sym, direction, px, stop, target, now_et)
        if ok and qty <= 0:
            ok, why = False, "ilość 0"
        if not ok:
            res["powod"] = "limity: " + why
            res["decyzja"] = None
            continue
        bar_end = entry.to_eastern(entry.utc_of(bar["t"] + INTERVAL_SEC["15m"]))
        row = {"czas": bar_end.strftime("%Y-%m-%d %H:%M"), "spolka": sym, "kierunek": SIDE[direction],
               "naglowek": res["naglowek"], "zrodlo": res["zrodlo"], "formacja_1h": res["formacja_txt"],
               "potwierdzenie_15m": res["potw_txt"], "trend_1d": res["trend_txt"], "wejscie": str(px),
               "stop": str(stop), "cel": str(target), "ilosc": str(qty)}
        rows.append(row)
        today_syms.add(sym)
        res["wiersz"] = row
        log("WEJŚCIE %s %s %s szt. po %s, stop %s, cel %s | %s" % (
            sym, SIDE[direction], qty, px, stop, target, res["naglowek"][:120]))
    log("wiadomości w oknie: %d, kandydaci: %d, wejścia: %d" % (
        len(items), len(results), sum(1 for r in results if r.get("wiersz"))))
    return results


# ---------------------------------------------------------------- dopasowane nagłówki (tylko zapis)

def headlines_path(root, day):
    return os.path.join(root, "naglowki", day.isoformat() + ".csv")


def decision_text(res):
    """Decyzja z oceny spółki (evaluate + limity). Przy braku zgodności: pierwszy sygnał,
    który nie potwierdza kierunku wiadomości, w kolejności 1d, 1h, 15m."""
    if res.get("wiersz"):
        return "wejście"
    why = res.get("powod", "")
    if why.startswith("limity: "):      # bez liczb w nawiasie: zmieniają się co krok, a decyzja nie
        return "limit: " + re.sub(r" \(.*\)$", "", why[len("limity: "):])
    if "trend" in res:
        for key, text in (("trend", "brak zgodności trendu 1d"), ("formacja", "brak formacji 1h"),
                          ("potw", "brak potwierdzenia 15m")):
            if res.get(key) != res["news"]:
                return text
    return "inny powód: " + (why or "nieznany")


def _headline_key(title, sym, rule):
    return feeds._key(title) or title, sym, rule


def headline_rows(now_utc, cfg, dmap, newsfeed, results, trace):
    """Wszystkie dopasowania nagłówek + spółka + reguła z okna wiadomości, każde raz, z decyzją
    dla spółki w tym kroku. Najstarsze nagłówki pierwsze."""
    decisions = dict(trace)
    decisions.update((r["spolka"], decision_text(r)) for r in results)
    out = {}
    items = newsfeed.window(entry.ts_of(now_utc), float(cfg.get("news_max_age_hours", 6)))
    for item in sorted(items, key=lambda i: i.get("time_ts") or 0):
        title = " ".join(item["title"].split())
        for eff in domino.effects_for(item, dmap):
            sym = eff["ticker"]
            row = out.setdefault(_headline_key(title, sym, eff["rule"]), {
                "czas_et": entry.to_eastern(now_utc).strftime("%Y-%m-%d %H:%M"), "spolka": sym,
                "regula": eff["rule"], "kierunek": eff["direction"], "naglowek": title,
                "zrodlo": item.get("source", ""),
                "decyzja": decisions.get(sym) or decisions.get("*") or "inny powód: nieznany"})
            if eff["direction"] not in row["kierunek"].split("/"):    # reguła w obie strony dla spółki
                row["kierunek"] += "/" + eff["direction"]
    return list(out.values())


def new_headlines(path, found):
    """Tylko wiersze, których dziś nie ma, albo z inną decyzją niż ostatnio zapisana."""
    last = {_headline_key(r["naglowek"], r["spolka"], r["regula"]): r["decyzja"] for r in read_journal(path)}
    return [r for r in found if last.get(_headline_key(r["naglowek"], r["spolka"], r["regula"])) != r["decyzja"]]


def append_headlines(path, new):
    if not new:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=HEADLINE_COLUMNS, lineterminator="\n")
    if not os.path.exists(path) or not os.path.getsize(path):
        w.writeheader()
    w.writerows(new)
    with open(path, "a", encoding="utf-8", newline="") as fh:
        fh.write(buf.getvalue())


def headline_stats(path):
    """(różne dopasowane nagłówki dziś, spółki choć raz pominięte przez wiadomości w obie strony)."""
    rows = read_journal(path)
    return (len({_headline_key(r["naglowek"], "", "") for r in rows}),
            len({r["spolka"] for r in rows if r["decyzja"] == BOTH_WAYS}))


def record_headlines(root, now_utc, cfg, dmap, newsfeed, results, trace, dry, log):
    """Zapis nagłówków kroku. Nigdy nie rzuca wyjątku: błąd idzie do logu. Zwraca liczby
    do raportu albo None. Próba (dry) nic nie zapisuje, pokazuje najwyżej 5 wierszy."""
    try:
        path = headlines_path(root, entry.to_eastern(now_utc).date())
        new = new_headlines(path, headline_rows(now_utc, cfg, dmap, newsfeed, results, trace))
        if dry:
            print("nagłówki (próba, bez zapisu): %d nowych wierszy" % len(new))
            for r in new[:5]:
                print("  " + " | ".join(r[k] for k in HEADLINE_COLUMNS))
            return None
        append_headlines(path, new)
    except Exception as e:
        log("błąd zapisu nagłówków: %s: %s" % (type(e).__name__, e))
    try:
        return None if dry else headline_stats(path)
    except Exception as e:
        log("błąd odczytu nagłówków: %s: %s" % (type(e).__name__, e))
        return None


# ---------------------------------------------------------------- raport dnia

def spy_change(market, start_day, end_utc):
    """% SPY od zamknięcia przed `start_day` do ostatniej znanej ceny przed end_utc."""
    day = market.bars("SPY", "1d", end_utc) or []
    intra = market.bars("SPY", "15m", end_utc) or []
    before = [b for b in day if entry.to_eastern(entry.utc_of(b["t"])).date() < start_day]
    if not before:
        return None
    base = before[-1]["c"]
    today = entry.to_eastern(end_utc).date()
    last = intra[-1]["c"] if intra and entry.to_eastern(entry.utc_of(intra[-1]["t"])).date() == today else day[-1]["c"]
    return (last / base - 1) * 100


def report(rows, day, now_utc, cfg, market, context, final=False, steps=None, headlines=None):
    budget = float(cfg["budget_usd"])
    closed_today = [r for r in rows if r.get("czas_wyjscia", "").startswith(day.isoformat())]
    opened_today = [r for r in rows if r["czas"].startswith(day.isoformat())]
    open_now = [r for r in rows if is_open(r)]
    closed = [r for r in rows if not is_open(r)]
    day_usd = sum(float(r["wynik_usd"]) for r in closed_today)
    all_usd = sum(float(r["wynik_usd"]) for r in closed)
    spy_day = spy_change(market, day, now_utc)
    first = min((datetime.datetime.strptime(r["czas"], "%Y-%m-%d %H:%M").date() for r in rows), default=day)
    spy_all = spy_change(market, first, now_utc)

    def pct(x):
        return "brak danych" if x is None else "%+.2f%%" % x

    out = ["# News-bot (papier): raport %s" % day.isoformat(), "",
           "%s %s ET. Tylko papier, bez brokera." % (
               "Raport końcowy sesji," if final else "Stan w trakcie sesji,",
               entry.to_eastern(now_utc).strftime("%Y-%m-%d %H:%M")), "",
           "## Wynik", "",
           "| | bot | SPY |", "| --- | --- | --- |",
           "| dziś | %+.2f $ (%+.2f%% budżetu %.0f $) | %s |" % (day_usd, day_usd / budget * 100, budget, pct(spy_day)),
           "| od startu (%s) | %+.2f $ (%+.2f%%) | %s |" % (first.isoformat(), all_usd, all_usd / budget * 100, pct(spy_all)),
           "",
           "Zamknięte dziś: %d, otwarte dziś: %d, otwarte teraz: %d z %d." % (
               len(closed_today), len(opened_today), len(open_now), cfg["max_positions"]), ""]
    if steps is not None:
        out.extend(["kroki dziś: %d z %d oczekiwanych" % (steps, len(expected_slots(day))), ""])
        out.extend(["nagłówki dziś: " + (
            "%d dopasowanych; spółki pominięte z powodu wiadomości w obie strony: %d" % headlines
            if headlines else "brak danych"), ""])

    def table(title, items, with_exit):
        out.extend(["## " + title, ""])
        if not items:
            out.extend(["Brak.", ""])
            return
        head = ["czas", "spółka", "kierunek", "wejście", "stop", "cel"]
        if with_exit:
            head += ["wyjście", "powód", "wynik $", "wynik %"]
        head.append("nagłówek")
        out.append("| " + " | ".join(head) + " |")
        out.append("|" + " --- |" * len(head))
        for r in items:
            cells = [r["czas"], r["spolka"], r["kierunek"], r["wejscie"], r["stop"], r["cel"]]
            if with_exit:
                cells += [r["wyjscie"], r["powod_wyjscia"], r["wynik_usd"], r["wynik_pct"]]
            cells.append(r["naglowek"].replace("|", "/")[:100])
            out.append("| " + " | ".join(cells) + " |")
        out.append("")

    table("Zamknięte dziś", closed_today, True)
    table("Otwarte", open_now, False)
    out.extend(["## Kontekst rynku (tylko do odczytu)", "", context or "brak danych", "",
                "Gotowe dla koordynatora", ""])
    return "\n".join(out)


# ---------------------------------------------------------------- uruchomienie

def make_logger(lines, now_et):
    def log(msg):
        line = "%s %s" % (now_et.strftime("%H:%M"), msg)
        lines.append(line)
        print(line)
    return log


def run_once(now_utc, cfg, dmap, rows, market, newsfeed, dry, root=JOURNAL_DIR, final=False):
    now_et = entry.to_eastern(now_utc)
    lines = []
    log = make_logger(lines, now_et)
    trace = {}
    results = step(rows, now_utc, cfg, dmap, market, newsfeed, log, trace)
    for res in results:
        if res.get("wiersz"):
            continue
        print("  - %s (%s, %s): %s" % (res["spolka"], res["news"], res["regula"], res.get("powod", "")))
        print("      nagłówek: %s" % res["naglowek"][:140])
    ctx = ""
    if entry.session(now_et.date()):
        ctx = context_line(market, dmap.get("context") or [], now_utc)
        log("kontekst: " + ctx)
    for e in market.errors + newsfeed.errors:
        log("błąd danych: " + e)
    market.errors, newsfeed.errors = [], []
    if final:
        log("koniec sesji: raport dzienny")
    if dry and entry.session(now_et.date()):
        record_headlines(root, now_utc, cfg, dmap, newsfeed, results, trace, True, log)
    if not dry and entry.session(now_et.date()):
        save_rows(root, rows, now_et, final)      # najpierw dziennik i stan, nagłówki dopiero po nich
        heads = record_headlines(root, now_utc, cfg, dmap, newsfeed, results, trace, False, log)
        steps = len(steps_done(read_state(state_path(root)), now_et.date()))
        os.makedirs(os.path.join(root, "log"), exist_ok=True)
        with open(os.path.join(root, "log", now_et.date().isoformat() + ".txt"), "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        os.makedirs(os.path.join(root, "raport"), exist_ok=True)
        with open(os.path.join(root, "raport", now_et.date().isoformat() + ".md"), "w", encoding="utf-8") as fh:
            fh.write(report(rows, now_et.date(), now_utc, cfg, market, ctx, final, steps, heads))
    return results


def fresh_inputs(dmap, now_utc):
    market = Market()
    nf = feeds.NewsFeed(dmap, domino.universe(dmap))
    nf.load(feeds.google_days(entry.ts_of(now_utc), entry.ts_of(entry.utc_now())))
    return market, nf


def replay(day, cfg, dmap, rows):
    """Cała sesja `day` co 15 min, na kopii dziennika, bez zapisu."""
    sess = entry.session(day)
    if not sess:
        raise BotError("%s nie jest dniem sesji NYSE" % day)
    first_utc = entry.eastern_to_utc(datetime.datetime.combine(day, sess[0]))
    market, nf = fresh_inputs(dmap, first_utc)
    print("powtórka %s: %d wiadomości pobranych, %d spółek w mapie" % (day, len(nf.items), len(domino.universe(dmap))))
    t = datetime.datetime.combine(day, sess[0]) + datetime.timedelta(minutes=15, seconds=STEP_OFFSET)
    end = datetime.datetime.combine(day, sess[1]) + datetime.timedelta(seconds=STEP_OFFSET)
    signals = []
    while t <= end:
        res = run_once(entry.eastern_to_utc(t), cfg, dmap, rows, market, nf, True)
        signals.extend(r for r in res if r.get("wiersz"))
        t += datetime.timedelta(minutes=int(cfg.get("step_minutes", 15)))
    print("\nPodsumowanie powtórki %s: %d wejść" % (day, len(signals)))
    for r in rows:
        if r["czas"].startswith(day.isoformat()):
            print("  %s %s %s wejście %s stop %s cel %s -> %s %s %s" % (
                r["czas"], r["spolka"], r["kierunek"], r["wejscie"], r["stop"], r["cel"],
                r.get("wyjscie") or "otwarta", r.get("powod_wyjscia", ""), r.get("wynik_usd", "")))
    return signals


# ---------------------------------------------------------------- stan (journal/news-bot/state.json)

def state_path(root=JOURNAL_DIR):
    return os.path.join(root, "state.json")


def empty_state():
    return {"paper": True, "open": [], "last_step": "", "final_report_day": "", "steps_day": "", "steps": []}


def read_state(path):
    """Stan bota. Brak pliku = pusty stan; zepsuty plik = BotError (nie nadpisujemy po cichu)."""
    if not os.path.exists(path):
        return empty_state()
    try:
        with open(path, encoding="utf-8-sig") as fh:
            st = json.load(fh)
    except (OSError, ValueError) as e:
        raise BotError("nie mogę odczytać stanu %s: %s" % (path, e))
    if not isinstance(st, dict) or not isinstance(st.get("open"), list):
        raise BotError("%s: stan musi mieć listę \"open\"" % path)
    for r in st["open"]:
        missing = [k for k in ("czas", "spolka", "kierunek", "wejscie", "stop", "cel", "ilosc") if not r.get(k)]
        if missing:
            raise BotError("%s: pozycja bez pól %s" % (path, ", ".join(missing)))
    out = empty_state()
    out.update(st)
    return out


def write_state(path, st):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, path)


def load_rows(root=JOURNAL_DIR):
    """Zamknięte transakcje z trades.csv + otwarte pozycje ze state.json (stan jest nadrzędny).
    Bez state.json otwarte pozycje są brane z trades.csv."""
    rows = read_journal(journal_path(root))
    if not os.path.exists(state_path(root)):
        return rows
    st = read_state(state_path(root))
    closed = [r for r in rows if not is_open(r)]
    opened = [{k: str(r.get(k, "")) for k in COLUMNS} for r in st["open"]]
    return sorted(closed + opened, key=lambda r: r["czas"])


def save_rows(root, rows, now_et, final=False):
    write_journal(journal_path(root), rows)
    st = read_state(state_path(root))
    st["paper"] = True
    st["open"] = [{k: r.get(k, "") for k in COLUMNS} for r in rows if is_open(r)]
    st["last_step"] = now_et.strftime("%Y-%m-%d %H:%M")
    if final:
        st["final_report_day"] = now_et.date().isoformat()
    slot = step_slot(now_et, final)
    if slot:
        st["steps"] = sorted(set(steps_done(st, now_et.date())) | {slot})
        st["steps_day"] = now_et.date().isoformat()
    write_state(state_path(root), st)


# ---------------------------------------------------------------- licznik kroków

def expected_slots(day):
    """Kwadranse, w których sesja powinna mieć krok: od otwarcia co 15 min i krok końcowy
    o zamknięciu (pełna sesja 27, krótsza do 13:00: 15). Bez sesji: pusta lista."""
    sess = entry.session(day)
    if not sess:
        return []
    t, close = (datetime.datetime.combine(day, x) for x in sess)
    out = []
    while t <= close:
        out.append(t.strftime("%H:%M"))
        t += datetime.timedelta(seconds=STEP_SEC)
    return out


def step_slot(now_et, final=False):
    """Kwadrans, do którego należy krok (krok końcowy = godzina zamknięcia), albo None poza sesją.
    Dwa kroki w jednym kwadransie liczą się raz."""
    slots = expected_slots(now_et.date())
    if not slots:
        return None
    if final:
        return slots[-1]
    slot = now_et.replace(minute=now_et.minute // 15 * 15).strftime("%H:%M")
    return slot if slot in slots[:-1] else None


def steps_done(st, day):
    return list(st.get("steps") or []) if st.get("steps_day") == day.isoformat() else []


# ---------------------------------------------------------------- sesja NYSE

try:
    from zoneinfo import ZoneInfo
    NY = ZoneInfo("America/New_York")
except Exception:              # brak bazy stref (np. Windows bez tzdata): reguła DST z trader-entry
    NY = None
FINAL_MINUTES = 45             # tyle po zamknięciu start jeszcze robi krok końcowy i raport


def to_ny(now_utc):
    """Naiwny UTC -> naiwny czas Nowego Jorku (strefa America/New_York)."""
    if NY is None:
        return entry.to_eastern(now_utc)
    return now_utc.replace(tzinfo=datetime.timezone.utc).astimezone(NY).replace(tzinfo=None)


def phase(now_utc):
    """(faza, opis): closed (brak sesji), before, open, final (do 45 min po zamknięciu), after."""
    et = to_ny(now_utc)
    day = et.date()
    if day.year not in entry.CALENDAR_YEARS:
        return "closed", "kalendarz NYSE w trader-entry nie obejmuje %d: trzeba go uzupełnić" % day.year
    ok, why = entry.trading_day(day)
    if not ok:
        return "closed", why
    o, c = entry.session(day)
    open_dt, close_dt = datetime.datetime.combine(day, o), datetime.datetime.combine(day, c)
    if et < open_dt:
        return "before", "przed otwarciem %s" % entry.hm(o)
    if et < close_dt:
        return "open", "sesja do %s" % entry.hm(c)
    if et < close_dt + datetime.timedelta(minutes=FINAL_MINUTES):
        return "final", "po zamknięciu %s" % entry.hm(c)
    return "after", "po sesji"


# ---------------------------------------------------------------- start z harmonogramu

def _git(*args):
    return subprocess.run(["git"] + list(args), cwd=PROJECT, capture_output=True, text=True)


def commit_and_push(day, git=_git):
    """Commit journal/news-bot i push. Przy odrzuconym push: jeden pull --rebase i jeszcze
    jeden push. Bez force push. Zwraca opis; nieudany push = BotError."""
    git("add", "journal/news-bot")
    if git("diff", "--cached", "--quiet").returncode == 0:
        return "bez zmian w journal/news-bot"
    r = git("commit", "-m", "news-bot: dziennik %s" % day)
    if r.returncode != 0:
        raise BotError("commit nie wyszedł: %s" % (r.stderr or r.stdout).strip())
    return push(git)


def push(git=_git):
    if git("push").returncode == 0:
        return "commit i push"
    r = git("pull", "--rebase")
    if r.returncode != 0:
        git("rebase", "--abort")
        raise PushError("pull --rebase nie wyszedł: %s" % (r.stderr or r.stdout).strip())
    r = git("push")
    if r.returncode != 0:
        raise PushError("push nie wyszedł po pull --rebase: %s" % (r.stderr or r.stdout).strip())
    return "commit i push (po pull --rebase)"


def scheduled(now_utc, cfg, dmap, dry, commit, root=JOURNAL_DIR, inputs=None, git=_git):
    """Jeden krok, tylko w sesji NYSE; po zamknięciu jeden krok końcowy z raportem dziennym.
    Zwraca fazę ("done": raport końcowy już był)."""
    ph, why = phase(now_utc)
    day = to_ny(now_utc).date()
    print("NYSE: %s (%s), %s ET" % (ph, why, to_ny(now_utc).strftime("%Y-%m-%d %H:%M")))
    if ph in ("closed", "before", "after"):
        return ph
    st = read_state(state_path(root))
    if ph == "final" and st.get("final_report_day") == day.isoformat():
        print("raport końcowy %s już jest" % day)
        return "done"
    rows = load_rows(root)
    market, nf = (inputs or fresh_inputs)(dmap, now_utc)
    run_once(now_utc, cfg, dmap, rows, market, nf, dry, root, final=(ph == "final"))
    if commit and not dry:
        print(commit_and_push(to_ny(now_utc).strftime("%Y-%m-%d %H:%M"), git))
    return ph


# ---------------------------------------------------------------- pętla

def next_slot(last_utc):
    """Następny krok po kroku z `last_utc`: początek kolejnego kwadransa + 40 s (naiwny UTC)."""
    return entry.utc_of(entry.ts_of(last_utc) // STEP_SEC * STEP_SEC + STEP_SEC + STEP_OFFSET)


def recent_step(st, now_utc):
    """Czas UTC ostatniego kroku ze stanu, gdy był mniej niż 10 min temu, inaczej None."""
    try:
        last = datetime.datetime.strptime(st.get("last_step") or "", "%Y-%m-%d %H:%M")
    except ValueError:
        return None
    age = to_ny(now_utc) - last
    if datetime.timedelta(0) <= age < datetime.timedelta(minutes=MIN_GAP_MINUTES):
        return now_utc - age
    return None


def loop(cfg, dmap, commit, root=JOURNAL_DIR, inputs=None, git=_git, clock=entry.utc_now, sleep=time.sleep,
         max_minutes=LOOP_MINUTES):
    """Pętla jednego uruchomienia. Zwraca (liczba kroków, liczba błędów, powód końca)."""
    deadline = clock() + datetime.timedelta(minutes=max_minutes)
    steps = errors = 0
    first, unpushed = True, False
    while True:
        now = clock()
        ph, why = phase(now)
        if ph in ("closed", "after"):
            end = "NYSE: %s (%s)" % (ph, why)
            break
        if ph == "before":
            opens = entry.eastern_to_utc(datetime.datetime.combine(
                to_ny(now).date(), entry.session(to_ny(now).date())[0]))
            if opens - now > datetime.timedelta(minutes=WAIT_OPEN_MINUTES):
                end = "do otwarcia ponad %d min, przejmie następny start" % WAIT_OPEN_MINUTES
                break
            print("czekam na otwarcie %s ET" % to_ny(opens).strftime("%H:%M"), flush=True)
            slot = opens + datetime.timedelta(seconds=STEP_OFFSET)
        else:
            last = recent_step(read_state(state_path(root)), now) if first and ph == "open" else None
            if last:
                print("ostatni krok %s ET był mniej niż %d min temu, nie dubluję" % (
                    to_ny(last).strftime("%H:%M"), MIN_GAP_MINUTES), flush=True)
                slot = max(next_slot(last), last + datetime.timedelta(minutes=MIN_GAP_MINUTES))
            else:
                try:
                    done = scheduled(now, cfg, dmap, False, commit, root, inputs, git)
                    steps += done != "done"
                    unpushed = False
                except PushError as e:       # krok jest zapisany lokalnie, wypchnie go następny
                    steps += 1
                    unpushed = True
                    print("BŁĄD: %s" % e, flush=True)
                except Exception as e:       # jeden zły krok nie kończy pętli
                    errors += 1
                    print("BŁĄD kroku: %s" % e, flush=True)
                    if not isinstance(e, BotError):
                        traceback.print_exc()
                if ph == "final" and read_state(state_path(root))["final_report_day"] == to_ny(now).date().isoformat():
                    end = "sesja zakończona, raport dzienny gotowy"
                    break
                slot = next_slot(now)
        first = False
        if max(slot, clock()) > deadline:
            end = "limit %d min, dalej przejmie następny start" % max_minutes
            break
        wait = (slot - clock()).total_seconds()
        if wait > 0:
            print("następny krok %s ET" % to_ny(slot).strftime("%H:%M:%S"), flush=True)
            sleep(wait)
    if unpushed:                             # ostatnia szansa, żeby stan nie zginął z maszyną
        sleep(30)
        try:
            print(push(git))
        except PushError as e:
            errors += 1
            print("BŁĄD: %s" % e)
    print("PĘTLA koniec: %s. Kroki: %d, błędy: %d." % (end, steps, errors), flush=True)
    return steps, errors, end


class SimClock:
    """Udawany zegar próby: sen przesuwa czas, nic nie czeka."""

    def __init__(self, now_utc):
        self.now = now_utc

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += datetime.timedelta(seconds=seconds)


@contextlib.contextmanager
def journal_copy(root=JOURNAL_DIR):
    """Kopia trades.csv i state.json w folderze tymczasowym (próba nie rusza dziennika)."""
    tmp = tempfile.mkdtemp()
    try:
        for path in (journal_path(root), state_path(root)):
            if os.path.exists(path):
                shutil.copy(path, tmp)
        yield tmp
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def loop_dry_run(start_utc, cfg, dmap, inputs=None, src=JOURNAL_DIR):
    """Próba pętli od `start_utc`: udawany zegar, kopia dziennika, bez commita. Dane rynkowe
    i wiadomości pobierane raz."""
    got = []

    def once(dm, now):
        if not got:
            got.append((inputs or fresh_inputs)(dm, now))
        return got[0]

    clock = SimClock(start_utc)
    with journal_copy(src) as tmp:
        print("PRÓBA pętli na kopii dziennika: bez czekania, bez zapisu i bez commita.")
        res = loop(cfg, dmap, False, tmp, once, None, clock, clock.sleep)
        path = os.path.join(tmp, "raport", to_ny(clock()).date().isoformat() + ".md")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                print("=== raport próby\n" + fh.read())
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="News-bot papierowy (bez brokera, bez kluczy).")
    ap.add_argument("--dry-run", action="store_true", help="nic nie zapisuje")
    ap.add_argument("--now", help='czas NY, np. "2026-12-18 11:00" (tylko z --dry-run)')
    ap.add_argument("--replay", help="dzień sesji RRRR-MM-DD: wszystkie kroki co 15 min, bez zapisu")
    ap.add_argument("--scheduled", action="store_true",
                    help="jeden krok, tylko w sesji NYSE; po zamknięciu raport dzienny")
    ap.add_argument("--loop", action="store_true",
                    help="pętla: czeka na otwarcie (do 90 min), krok co 15 min, raport po sesji, maks. 340 min; "
                         "z --dry-run bez --now tylko jeden krok")
    ap.add_argument("--commit", action="store_true", help="z --scheduled / --loop: commit i push journal/news-bot")
    a = ap.parse_args(argv)
    try:
        cfg = read_limits()
        dmap = domino.load_map(MAP)
        if a.now and not a.dry_run:
            raise BotError("--now tylko z --dry-run")
        rows = load_rows()
        if a.replay:
            replay(datetime.date.fromisoformat(a.replay), cfg, dmap, rows)
        elif a.loop and not a.dry_run:
            return 2 if loop(cfg, dmap, a.commit)[1] else 0
        elif a.loop and a.now:
            return 2 if loop_dry_run(entry.parse_now(a.now), cfg, dmap)[1] else 0
        elif a.scheduled or a.loop:
            scheduled(entry.parse_now(a.now) if a.now else entry.utc_now(), cfg, dmap, a.dry_run, a.commit)
        else:
            now = entry.parse_now(a.now) if a.now else entry.utc_now()
            market, nf = fresh_inputs(dmap, now)
            run_once(now, cfg, dmap, rows, market, nf, a.dry_run)
    except (BotError, domino.MapError, entry.EntryError) as e:
        print("BŁĄD: %s" % e)
        return 2
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
