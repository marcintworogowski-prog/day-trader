"""Wiadomości z darmowych RSS bez klucza: Yahoo Finance (ogólne: indeksy, oraz
per spółka) i Google News (wyszukiwanie). Biblioteka standardowa.
"""

import datetime
import email.utils
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

UA = "Mozilla/5.0 (compatible; day-trader-news-bot/1.0; paper only)"
YAHOO = "https://feeds.finance.yahoo.com/rss/2.0/headline?s=%s&region=US&lang=en-US"
GOOGLE = "https://news.google.com/rss/search?q=%s+when:%dd&hl=en-US&gl=US&ceid=US:en"
BATCH = 1         # spółek w jednym zapytaniu Yahoo (1: wiadomo, której spółki dotyczy)
PAUSE = 0.3       # sekundy między zapytaniami
BACKOFF = 10      # sekundy przed ponowną próbą po HTTP 429
EPOCH = datetime.datetime(1970, 1, 1)


def http_get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, */*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def parse_time(value):
    """RFC 822 albo ISO 8601 -> sekundy Unix (UTC) albo None."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        d = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        d = None
    if d is None:
        try:
            d = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is not None:
        d = (d - d.utcoffset()).replace(tzinfo=None)
    return int((d - EPOCH).total_seconds())


def _child(el, name):
    for c in el:
        if c.tag.rsplit("}", 1)[-1] == name:
            return c
    return None


def _text(el, name):
    c = _child(el, name)
    return (c.text or "").strip() if c is not None else ""


def parse_rss(text, source, feed_ticker=None):
    """RSS 2.0 -> [{id, title, source, link, time_ts, feed_ticker}]."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise ValueError("RSS %s nie jest poprawnym XML: %s" % (source, e))
    out = []
    for it in root.iter("item"):
        title = _text(it, "title")
        if not title:
            continue
        src = source
        s = _child(it, "source")
        if s is not None and (s.text or "").strip():
            name = s.text.strip()
            src = "%s / %s" % (source, name)
            if title.endswith(" - " + name):
                title = title[: -len(" - " + name)].strip()
        link = _text(it, "link")
        out.append({"id": _text(it, "guid") or link or title, "title": title, "source": src, "link": link,
                    "time_ts": parse_time(_text(it, "pubDate")), "feed_ticker": feed_ticker})
    return out


def google_days(now_ts, real_now_ts):
    """Ile dni wstecz pytać Google (when:Nd), żeby objąć `now` i okno wiadomości."""
    back = max(0.0, (real_now_ts - now_ts) / 86400.0)
    return max(1, int(math.ceil(back)) + 1)


def _key(title):
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


class NewsFeed:
    """Zbiera wiadomości raz (w powtórce dnia jeden zestaw na wszystkie kroki)
    i filtruje po czasie. `fetch` podmienialny w testach."""

    def __init__(self, dmap, tickers, fetch=http_get, sleep=time.sleep):
        self.dmap, self.tickers = dmap, list(tickers)
        self.fetch, self.sleep = fetch, sleep
        self.items, self.errors, self.loaded = [], [], False

    def urls(self, days):
        out = []
        general = self.dmap.get("yahoo_general") or []
        if general:
            out.append((YAHOO % urllib.parse.quote(",".join(general), safe=","), "Yahoo Finance", None))
        for i in range(0, len(self.tickers), BATCH):
            part = self.tickers[i:i + BATCH]
            out.append((YAHOO % ",".join(part), "Yahoo Finance", part))
        for q in self.dmap.get("google_queries") or []:
            out.append((GOOGLE % (urllib.parse.quote_plus(q), days), "Google News", None))
        return out

    def load(self, days=1):
        seen = set()
        for url, source, part in self.urls(days):
            try:
                try:
                    text = self.fetch(url)
                except urllib.error.HTTPError as e:
                    if e.code != 429:
                        raise
                    self.sleep(BACKOFF)          # jedna ponowna próba po "za dużo zapytań"
                    text = self.fetch(url)
                items = parse_rss(text, source)
            except (OSError, ValueError) as e:
                self.errors.append("%s: %s" % (url.split("?")[0], e))
                continue
            for it in items:
                if part:   # kanał kilku spółek: spółkę ustalamy z nazwy, a gdy jedna, z kanału
                    it["feed_ticker"] = part[0] if len(part) == 1 else None
                k = _key(it["title"])
                if k in seen:
                    continue
                seen.add(k)
                self.items.append(it)
            self.sleep(PAUSE)
        self.loaded = True
        return self

    def window(self, now_ts, max_age_hours):
        """Wiadomości opublikowane w (now - max_age, now]. Bez czasu: pomijane."""
        lo = now_ts - int(max_age_hours * 3600)
        return [i for i in self.items if i.get("time_ts") is not None and lo < i["time_ts"] <= now_ts]
