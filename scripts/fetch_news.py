import json
import os
import re
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

WIB = timezone(timedelta(hours=7))
NOW_WIB = datetime.now(WIB)

os.makedirs("data", exist_ok=True)

NOISE_WORDS = [
    "spacex", "starship", "rocket", "boeing", "disney", "netflix", "apple",
    "tesla", "nvidia", "shopify", "bitcoin", "crypto", "ethereum", "solana",
    "stock stories", "swiss alps", "wealthy", "homes", "insurers",
    "software engineer", "software engineers", "coding", "programmer",
    "rare-earth stocks", "movie", "celebrity", "sports", "nfl", "nba"
]

def is_noise(text):
    low = text.lower()
    return any(w in low for w in NOISE_WORDS)

def has_whole_word(text, word):
    return re.search(r'\b' + re.escape(word.lower()) + r'\b', text.lower()) is not None

def translate_to_id(text):
    try:
        q = urllib.parse.quote(text)
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=id&dt=t&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            translated = "".join([part[0] for part in data[0] if part and part[0]])
            return translated if translated else text
    except Exception:
        return text

def fetch_yahoo_quote(symbol):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?interval=1d&range=2d"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            meta = data["chart"]["result"][0]["meta"]
            price = meta.get("regularMarketPrice", 0)
            prev = meta.get("chartPreviousClose", price)
            pct = ((price - prev) / prev * 100) if prev else 0
            return round(float(price), 3), round(float(pct), 2)
    except Exception:
        return None, None

def build_intermarket():
    dxy_p, dxy_c = fetch_yahoo_quote("DX-Y.NYB")
    us10_p, us10_c = fetch_yahoo_quote("^TNX")
    vix_p, vix_c = fetch_yahoo_quote("^VIX")

    prev_data = {}
    if os.path.exists("data/intermarket.json"):
        try:
            with open("data/intermarket.json", "r", encoding="utf-8") as f:
                prev_data = json.load(f)
        except Exception:
            pass

    payload = {
        "updated_wib": NOW_WIB.strftime("%d %b %Y %H:%M WIB"),
        "dxy": {"price": dxy_p or prev_data.get("dxy", {}).get("price", 106.35), "change_pct": dxy_c if dxy_c is not None else 0.0},
        "us10y": {"price": us10_p or prev_data.get("us10y", {}).get("price", 5.02), "change_pct": us10_c if us10_c is not None else 0.0},
        "vix": {"price": vix_p or prev_data.get("vix", {}).get("price", 16.40), "change_pct": vix_c if vix_c is not None else 0.0}
    }
    with open("data/intermarket.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

def parse_ff_feed(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return []

def fetch_te_actuals():
    actual_map = {}
    try:
        url = "https://tradingeconomics.com/calendar"
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html"
        })
        with urllib.request.urlopen(req, timeout=12) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
            rows = re.findall(r'<tr[^>]*data-event="([^"]+)"[^>]*>(.*?)</tr>', html, re.S | re.I)
            for ev_name, row_html in rows:
                act_m = re.search(r'id="actual"[^>]*>([^<]+)<', row_html, re.I)
                if act_m:
                    val = act_m.group(1).strip()
                    if val and val != "&nbsp;":
                        actual_map[ev_name.strip().lower()] = val
    except Exception:
        pass
    return actual_map

def build_calendar():
    existing = {}
    month_key = NOW_WIB.strftime("%Y-%m")
    if os.path.exists("data/calendar.json"):
        try:
            with open("data/calendar.json", "r", encoding="utf-8") as f:
                old = json.load(f)
                if old.get("month_key") == month_key:
                    for item in old.get("events", []):
                        existing[item["id"]] = item
        except Exception:
            pass

    te_actuals = fetch_te_actuals()
    raw_items = parse_ff_feed("https://nfs.faireconomy.media/ff_calendar_thisweek.json") + \
                parse_ff_feed("https://nfs.faireconomy.media/ff_calendar_nextweek.json")

    days_id = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
    months_id = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

    for ev in raw_items:
        if str(ev.get("impact", "")).lower() != "high":
            continue
        date_str = ev.get("date", "")
        try:
            dt = datetime.fromisoformat(date_str).astimezone(WIB)
        except Exception:
            continue
        if dt.strftime("%Y-%m") != month_key:
            continue

        title = ev.get("title", "").strip()
        country = ev.get("country", "").strip().upper()
        ev_id = f"{dt.strftime('%Y%m%d%H%M')}_{country}_{re.sub(r'[^a-zA-Z0-9]', '', title)[:20]}"

        prev_val = ev.get("previous", "") or "-"
        fcst_val = ev.get("forecast", "") or "-"
        act_val = ev.get("actual", "").strip()

        if not act_val:
            for k, v in te_actuals.items():
                if title.lower() in k or k in title.lower():
                    act_val = v
                    break

        if not act_val and ev_id in existing and existing[ev_id].get("actual"):
            act_val = existing[ev_id]["actual"]

        day_label = f"{days_id[dt.weekday()]}, {dt.day} {months_id[dt.month]}"
        time_label = dt.strftime("%H:%M WIB")

        existing[ev_id] = {
            "id": ev_id,
            "timestamp": int(dt.timestamp()),
            "date_wib": day_label,
            "time_wib": time_label,
            "country": country,
            "impact": "High",
            "title": title,
            "previous": prev_val,
            "forecast": fcst_val,
            "actual": act_val
        }

    events_sorted = sorted(existing.values(), key=lambda x: x["timestamp"])
    out = {
        "month_key": month_key,
        "month_label": f"{months_id[NOW_WIB.month].upper()} {NOW_WIB.year}",
        "updated_wib": NOW_WIB.strftime("%d %b %Y %H:%M WIB"),
        "events": events_sorted
    }
    with open("data/calendar.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

def fetch_news():
    feeds = [
        ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml", "USD"),
        ("ECB Central Bank", "https://www.ecb.europa.eu/rss/press.html", "EUR"),
        ("Bank of England", "https://www.bankofengland.co.uk/rss/news", "GBP"),
        ("Bank of Japan", "https://www.boj.or.jp/en/rss/whatsnew.xml", "JPY"),
        ("MarketWatch Macro", "https://feeds.content.dowjones.io/public/rss/mw_topstories", "USD"),
        ("CNBC Economy", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258", "USD")
    ]
    items = []
    seen = set()

    for source, url, default_ccy in feeds:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            for elem in root.findall(".//item")[:10]:
                title_el = elem.find("title")
                link_el = elem.find("link")
                pub_el = elem.find("pubDate")
                if title_el is None or not title_el.text:
                    continue
                title = title_el.text.strip()
                if is_noise(title) or title.lower() in seen:
                    continue
                seen.add(title.lower())

                ts = int(NOW_WIB.timestamp())
                pub_wib = NOW_WIB.strftime("%d %b, %H.%M WIB")
                if pub_el is not None and pub_el.text:
                    try:
                        from email.utils import parsedate_to_datetime
                        dt = parsedate_to_datetime(pub_el.text).astimezone(WIB)
                        ts = int(dt.timestamp())
                        months_id = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
                        pub_wib = f"{dt.day} {months_id[dt.month]}, {dt.strftime('%H.%M WIB')}"
                    except Exception:
                        pass

                title_id = translate_to_id(title)
                ccy = default_ccy
                for c in ["USD", "EUR", "GBP", "JPY", "AUD", "CAD", "CHF"]:
                    if has_whole_word(title, c):
                        ccy = c
                        break

                bias = "NETRAL"
                if any(has_whole_word(title, w) for w in ["hike", "hawkish", "surge", "inflation", "tightening", "strong", "beat"]):
                    bias = "BULLISH"
                elif any(has_whole_word(title, w) for w in ["cut", "dovish", "drop", "recession", "slowdown", "weak", "insolvency", "cuts"]):
                    bias = "BEARISH"
                elif any(has_whole_word(title, w) for w in ["war", "conflict", "sanctions", "tariff", "tariffs", "crisis", "geopolitical"]):
                    bias = "RISK-OFF"

                items.append({
                    "source": source,
                    "title": title,
                    "title_id": title_id,
                    "link": link_el.text.strip() if link_el is not None and link_el.text else "#",
                    "timestamp": ts,
                    "published_wib": pub_wib,
                    "currency": ccy,
                    "bias": bias
                })
        except Exception:
            continue

    items.sort(key=lambda x: x["timestamp"], reverse=True)
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump({"updated_wib": NOW_WIB.strftime("%d %b %Y %H:%M WIB"), "items": items[:35]}, f, indent=2)

def update_rates():
    rates = {
        "updated_wib": NOW_WIB.strftime("%d %b %Y %H:%M WIB"),
        "rates": {"USD": 4.50, "EUR": 3.15, "GBP": 4.75, "JPY": 0.25, "AUD": 4.35, "CAD": 3.25, "CHF": 0.50}
    }
    with open("data/rates.json", "w", encoding="utf-8") as f:
        json.dump(rates, f, indent=2)

if __name__ == "__main__":
    build_intermarket()
    build_calendar()
    fetch_news()
    update_rates()
