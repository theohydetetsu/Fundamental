import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

WIB = timezone(timedelta(hours=7))

RSS_FEEDS = [
    ("Federal Reserve Official", "USD", "https://www.federalreserve.gov/feeds/press_all.xml"),
    ("ECB Press Releases", "EUR", "https://www.ecb.europa.eu/rss/press.html"),
    ("Bank of England News", "GBP", "https://www.bankofengland.co.uk/rss/news"),
    ("Bank of Japan News", "JPY", "https://www.boj.or.jp/en/rss/whatsnew.xml"),
    ("CNBC World Macro", "USD", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362"),
    ("FXStreet News", "USD", "https://www.fxstreet.com/rss/news")
]

NOISE_KEYWORDS = [
    "spacex", "starship", "falcon 9", "rocket", "nasa", "boeing", "airbus",
    "shopify", "nvidia", "apple", "tesla", "amazon", "microsoft", "meta",
    "alphabet", "google", "netflix", "disney", "walmart", "earnings", "ipo", "dividend"
]

def is_noise(title, desc):
    txt = f"{title} {desc}".lower()
    return any(k in txt for k in NOISE_KEYWORDS)

def detect_currency(title, default_curr):
    t = title.lower()
    if any(w in t for w in ["gold", "bullion", "xau"]): return "XAU"
    if any(w in t for w in ["ecb", "eurozone", "lagarde", "eur/"]): return "EUR"
    if any(w in t for w in ["bank of england", "boe", "uk ", "britain", "sterling", "gbp"]): return "GBP"
    if any(w in t for w in ["bank of japan", "boj", "yen", "tokyo", "jpy"]): return "JPY"
    if any(w in t for w in ["rba", "australia", "aud"]): return "AUD"
    if any(w in t for w in ["bank of canada", "boc", "cad"]): return "CAD"
    return default_curr

def fetch_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read()

def fetch_news():
    articles = []
    seen = set()
    for source, def_curr, url in RSS_FEEDS:
        try:
            raw = fetch_url(url)
            root = ET.fromstring(raw)
            for item in root.findall(".//item")[:10]:
                title = (item.findtext("title") or "").strip()
                desc = (item.findtext("description") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub = (item.findtext("pubDate") or "").strip()
                if not title or title in seen or is_noise(title, desc):
                    continue
                seen.add(title)
                articles.append({
                    "source": source,
                    "currency": detect_currency(title, def_curr),
                    "title": title,
                    "summary_source": desc[:260],
                    "link": link,
                    "published": pub
                })
        except Exception:
            continue
    now_wib = datetime.now(WIB).strftime("%d %b %Y %H:%M WIB")
    os.makedirs("data", exist_ok=True)
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump({"updated_at": now_wib, "articles": articles[:40]}, f, ensure_ascii=False, indent=2)

def fetch_intermarket():
    symbols = {"DXY": "DX-Y.NYB", "US10Y": "^TNX", "XAU": "GC=F", "VIX": "^VIX"}
    quotes = {}
    for key, sym in symbols.items():
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval=1d&range=5d"
            data = json.loads(fetch_url(url).decode("utf-8"))
            meta = data["chart"]["result"][0]["meta"]
            price = float(meta["regularMarketPrice"])
            prev = float(meta.get("chartPreviousClose") or price)
            chg = ((price - prev) / prev * 100) if prev else 0.0
            quotes[key] = {"price": round(price, 3), "chg": round(chg, 2)}
        except Exception:
            pass
    if quotes:
        now_wib = datetime.now(WIB).strftime("%d %b %Y %H:%M WIB")
        with open("data/intermarket.json", "w", encoding="utf-8") as f:
            json.dump({"updated_at": now_wib, "quotes": quotes}, f, ensure_ascii=False, indent=2)

def fetch_calendar():
    now_wib = datetime.now(WIB)
    month_key = now_wib.strftime("%Y-%m")
    month_label = now_wib.strftime("%B %Y")
    existing = {}
    if os.path.exists("data/calendar.json"):
        try:
            with open("data/calendar.json", "r", encoding="utf-8") as f:
                old = json.load(f)
                if old.get("month_key") == month_key:
                    for ev in old.get("events", []):
                        existing[ev["id"]] = ev
        except Exception:
            pass

    feeds = [
        "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
        "https://nfs.faireconomy.media/ff_calendar_nextweek.json"
    ]
    for u in feeds:
        try:
            items = json.loads(fetch_url(u).decode("utf-8"))
            for it in items:
                if it.get("impact") != "High":
                    continue
                dt = datetime.fromisoformat(it["date"]).astimezone(WIB)
                if dt.strftime("%Y-%m") != month_key:
                    continue
                ev_id = f"{it.get('country')}_{it.get('title')}_{dt.strftime('%Y%m%d%H%M')}"
                act = (it.get("actual") or "").strip()
                fcst = (it.get("forecast") or "").strip()
                surprise = "PENDING"
                if act and fcst:
                    try:
                        a_num = float(act.replace("%", "").replace("K", "").replace("M", "").replace("B", ""))
                        f_num = float(fcst.replace("%", "").replace("K", "").replace("M", "").replace("B", ""))
                        if a_num > f_num: surprise = "BEAT"
                        elif a_num < f_num: surprise = "MISS"
                    except Exception:
                        pass
                existing[ev_id] = {
                    "id": ev_id,
                    "currency": it.get("country", "USD"),
                    "title": it.get("title", ""),
                    "iso_time": dt.isoformat(),
                    "wib_label": dt.strftime("%a, %d %b • %H:%M WIB"),
                    "previous": it.get("previous", "-"),
                    "forecast": fcst or "-",
                    "actual": act or "Menunggu",
                    "surprise": surprise
                }
        except Exception:
            continue

    events = sorted(existing.values(), key=lambda x: x["iso_time"])
    with open("data/calendar.json", "w", encoding="utf-8") as f:
        json.dump({"month_key": month_key, "month_label": month_label, "events": events}, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    fetch_news()
    fetch_intermarket()
    fetch_calendar()
