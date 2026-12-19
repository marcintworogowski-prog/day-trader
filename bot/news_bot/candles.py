"""Świece: trend 1d (zamknięcie względem SMA50), formacja 1h (TA-Lib, wszystkie
funkcje CDL) i potwierdzenie 15m. Do tego zgodność czterech sygnałów.

TA-Lib zwraca dla każdej świecy +100 / +200 (formacja wzrostowa), -100 / -200
(spadkowa) albo 0. Kilka funkcji TA-Lib opisuje tylko niezdecydowanie rynku
i zawsze zwraca +100 bez względu na kierunek (np. CDLDOJI): one są w NEUTRAL,
są liczone i pokazywane, ale nie dają kierunku.
"""

import numpy as np
import talib

CDL = sorted(f for f in talib.get_functions() if f.startswith("CDL"))
NEUTRAL = {
    "CDLDOJI", "CDLLONGLEGGEDDOJI", "CDLRICKSHAWMAN", "CDLSPINNINGTOP",
    "CDLHIGHWAVE", "CDLSHORTLINE", "CDLLONGLINE", "CDLGRAVESTONEDOJI",
    "CDLDRAGONFLYDOJI",
}
UP, DOWN = "up", "down"


def _arrays(bars):
    return [np.asarray([float(b[k]) for b in bars], dtype=np.float64) for k in ("o", "h", "l", "c")]


def patterns(bars, lookback=2):
    """[(nazwa, znak, indeks)] formacji na ostatnich `lookback` świecach (bez neutralnych z kierunkiem 0)."""
    if len(bars) < 2:
        return []
    o, h, l, c = _arrays(bars)
    n = len(bars)
    start = max(0, n - lookback)
    found = []
    for name in CDL:
        out = getattr(talib, name)(o, h, l, c)
        for i in range(start, n):
            v = int(out[i])
            if v:
                sign = 0 if name in NEUTRAL else (1 if v > 0 else -1)
                found.append((name, sign, i))
    return found


def pattern_direction(found):
    """(kierunek albo None, opis). Formacje wzrostowe i spadkowe naraz = None."""
    ups = sorted({f[0][3:] for f in found if f[1] > 0})
    downs = sorted({f[0][3:] for f in found if f[1] < 0})
    neutral = sorted({f[0][3:] for f in found if f[1] == 0})
    parts = []
    if ups:
        parts.append("wzrostowe: " + ", ".join(ups))
    if downs:
        parts.append("spadkowe: " + ", ".join(downs))
    if neutral:
        parts.append("neutralne: " + ", ".join(neutral))
    text = "; ".join(parts) or "brak"
    if ups and not downs:
        return UP, text
    if downs and not ups:
        return DOWN, text
    return None, text


def sma(values, n):
    if n <= 0 or len(values) < n:
        return None
    return sum(values[-n:]) / float(n)


def trend(daily_bars, n=50):
    """(kierunek albo None, opis). Ostatnie zamknięcie (dni zakończone) względem SMA z n dni."""
    closes = [float(b["c"]) for b in daily_bars]
    avg = sma(closes, n)
    if avg is None:
        return None, "za mało dni (%d z %d)" % (len(closes), n)
    last = closes[-1]
    text = "zamknięcie %.2f vs SMA%d %.2f" % (last, n, avg)
    if last > avg:
        return UP, text
    if last < avg:
        return DOWN, text
    return None, text


def confirm_15m(bars):
    """(kierunek albo None, opis). Ostatnia zakończona świeca 15m: wzrostowa i zamknięcie
    nad maksimum poprzedniej (kupno) albo spadkowa i zamknięcie pod minimum poprzedniej (krótka)."""
    if len(bars) < 2:
        return None, "za mało świec 15m"
    prev, cur = bars[-2], bars[-1]
    if cur["c"] > cur["o"] and cur["c"] > prev["h"]:
        return UP, "zamknięcie %.2f nad maks. poprzedniej %.2f" % (cur["c"], prev["h"])
    if cur["c"] < cur["o"] and cur["c"] < prev["l"]:
        return DOWN, "zamknięcie %.2f pod min. poprzedniej %.2f" % (cur["c"], prev["l"])
    return None, "brak (zamknięcie %.2f, poprzednia %.2f-%.2f)" % (cur["c"], prev["l"], prev["h"])


def aligned(news_dir, trend_dir, pattern_dir, confirm_dir):
    """Kierunek, gdy wszystkie cztery sygnały są zgodne i znane; inaczej None."""
    sig = (news_dir, trend_dir, pattern_dir, confirm_dir)
    if sig[0] in (UP, DOWN) and all(s == sig[0] for s in sig):
        return sig[0]
    return None
