"""Mapa domina: nagłówek -> reguły -> spółki z kierunkiem (up / down).

Słowo kluczowe bez gwiazdki pasuje tylko do całego wyrazu ("war" nie trafi
w "warning"), z gwiazdką na końcu wyrazu do jego początku ("tariff*" trafi
w "tariffs"). Fraza z kilku słów pasuje przy dowolnych odstępach.
Biblioteka standardowa.
"""

import json
import re

DIRECTIONS = ("up", "down")
_EDGE = r"(?<![a-z0-9])"
_END = r"(?![a-z0-9])"


class MapError(Exception):
    pass


def _word(w):
    if w.endswith("*"):
        return re.escape(w[:-1]) + r"[a-z0-9'\-]*"
    return re.escape(w)


def compile_keyword(kw):
    kw = kw.strip().lower()
    if not kw or kw == "*":
        raise MapError("puste słowo kluczowe")
    body = r"\s+".join(_word(w) for w in kw.split())
    tail = "" if kw.endswith("*") else _END
    return re.compile(_EDGE + body + tail)


def normalize(text):
    text = (text or "").lower().replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text)


def load_map(path):
    with open(path, encoding="utf-8-sig") as fh:
        data = json.load(fh)
    return compile_map(data)


def compile_map(data):
    """Sprawdza mapę i kompiluje wzorce. Błąd mapy = MapError z opisem."""
    if not isinstance(data, dict):
        raise MapError("mapa musi być obiektem JSON")
    sectors = data.get("sectors") or {}
    companies = data.get("companies") or {}
    rules = []
    for i, r in enumerate(data.get("rules") or []):
        rid = r.get("id") or "reguła %d" % (i + 1)
        groups = r.get("match") or []
        if not groups or not all(isinstance(g, list) and g for g in groups):
            raise MapError("%s: 'match' musi być listą niepustych list słów" % rid)
        effects = r.get("effects") or []
        if not effects:
            raise MapError("%s: brak 'effects'" % rid)
        for e in effects:
            if e.get("direction") not in DIRECTIONS:
                raise MapError("%s: kierunek musi być up albo down, nie %r" % (rid, e.get("direction")))
            keys = [k for k in ("sector", "ticker", "subject") if e.get(k)]
            if len(keys) != 1:
                raise MapError("%s: efekt potrzebuje dokładnie jednego z: sector, ticker, subject" % rid)
            if e.get("sector") and e["sector"] not in sectors:
                raise MapError("%s: nieznany sektor %r" % (rid, e["sector"]))
        rules.append({
            "id": rid,
            "category": r.get("category", ""),
            "match": [[(kw, compile_keyword(kw)) for kw in g] for g in groups],
            "none": [compile_keyword(kw) for kw in (r.get("none") or [])],
            "effects": effects,
        })
    aliases = []
    for sym, names in companies.items():
        for n in names:
            aliases.append((sym.upper(), compile_keyword(n)))
    out = dict(data)
    out["rules"] = rules
    out["aliases"] = aliases
    out["sectors"] = {k: [s.upper() for s in v] for k, v in sectors.items()}
    return out


def universe(dmap):
    """Wszystkie spółki z mapy (sektory, cele 'ticker' i firmy z nazwami), posortowane."""
    syms = set()
    for v in dmap["sectors"].values():
        syms.update(v)
    for r in dmap["rules"]:
        for e in r["effects"]:
            if e.get("ticker"):
                syms.add(e["ticker"].upper())
    syms.update(s for s, _ in dmap["aliases"])
    return sorted(syms)


def match_rules(text, dmap):
    """[(reguła, [trafione słowa])] dla nagłówka."""
    t = normalize(text)
    hits = []
    for r in dmap["rules"]:
        if any(p.search(t) for p in r["none"]):
            continue
        words = []
        for g in r["match"]:
            found = [kw for kw, p in g if p.search(t)]
            if not found:
                break
            words.append(found[0])
        else:
            hits.append((r, words))
    return hits


def subjects(text, dmap, feed_ticker=None):
    """Spółki, których dotyczy nagłówek: z nazw w mapie, a gdy brak, z kanału spółki."""
    t = normalize(text)
    found = []
    for sym, p in dmap["aliases"]:
        if sym not in found and p.search(t):
            found.append(sym)
    if not found and feed_ticker:
        found = [feed_ticker.upper()]
    return found


def effects_for(item, dmap):
    """Nagłówek -> [{ticker, direction, rule, category, words}]."""
    text = item.get("title", "")
    out = []
    for r, words in match_rules(text, dmap):
        for e in r["effects"]:
            if e.get("sector"):
                targets = dmap["sectors"][e["sector"]]
            elif e.get("ticker"):
                targets = [e["ticker"].upper()]
            else:
                targets = subjects(text, dmap, item.get("feed_ticker"))
            for sym in targets:
                out.append({"ticker": sym, "direction": e["direction"], "rule": r["id"],
                            "category": r["category"], "words": words})
    return out


def news_directions(items, dmap):
    """{ticker: {direction, item, rule, conflict}} z listy wiadomości (najnowsze pierwsze).
    Spółka z wiadomościami w obie strony dostaje conflict=True i direction=None."""
    seen = {}
    for item in sorted(items, key=lambda i: i.get("time_ts") or 0, reverse=True):
        for eff in effects_for(item, dmap):
            sym = eff["ticker"]
            cur = seen.get(sym)
            if cur is None:
                seen[sym] = {"direction": eff["direction"], "item": item, "rule": eff["rule"],
                             "category": eff["category"], "dirs": {eff["direction"]}, "conflict": False}
            else:
                cur["dirs"].add(eff["direction"])
    for v in seen.values():
        if len(v["dirs"]) > 1:
            v["conflict"] = True
            v["direction"] = None
    return seen
