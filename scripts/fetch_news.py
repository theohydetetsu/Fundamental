import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

WIB = timezone(timedelta(hours=7))

RSS_FEEDS = [
    ("FXStreet Forex & Macro", "https://www.fxstreet.com/rss/news"),
    ("CNBC Economy", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258"),
    ("CNBC World Macro", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362"),
    ("MarketWatch Macro", "https://feeds.content.dowjones.io/public/rss/mw_realtimeheadlines"),
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml"),
    ("ECB Press", "https://www.ecb.europa.eu/rss/press.html"),
    ("Bank of England", "https://www.bankofengland.co.uk/rss/news"),
    ("Bank of Japan", "https://www.boj.or.jp/en/rss/whatsnew.xml"),
    ("RBA Australia", "https://www.rba.gov.au/rss/rss-cb-media-releases.xml"),
    ("Bank of Canada", "https://www.bankofcanada.ca/content_type/press-releases/feed/")
]

NOISE_WORDS = [
    "stock", "stocks", "shares", "nasdaq", "s&p 500", "dow jones", "wall street",
    "earnings", "ipo", "dividend", "ceo", "nvidia", "apple", "tesla", "microsoft",
    "amazon", "meta", "alphabet", "google", "netflix", "boeing", "disney",
    "spacex", "starship", "rocket", "bitcoin", "crypto", "ethereum", "solana",
    "retirement", "retire", "pension", "401k", "social security", "vacation",
    "travel", "anniversary", "luxury home", "real estate", "mortgage rate",
    "software engineer", "ai bubble", "movie", "sports", "nfl", "nba"
]

def has_whole_word(text, word):
    pattern = r'(?<![a-z0-9])' + re.escape(word.lower()) + r'(?![a-z0-9])'
    return re.search(pattern, text.lower()) is not None

def is_clean_macro(title):
    t = title.lower()
    for w in NOISE_WORDS:
        if has_whole_word(t, w):
            return False
    return True

def detect_currency_and_bias(title):
    t = title.lower()
    currency = "USD"
    if any(has_whole_word(t, k) for k in ["ecb", "euro", "eurozone", "lagarde", "germany", "german", "france"]):
        currency = "EUR"
    elif any(has_whole_word(t, k) for k in ["boe", "bank of england", "uk", "britain", "british", "sterling", "gbp", "bailey"]):
        currency = "GBP"
    elif any(has_whole_word(t, k) for k in ["boj", "bank of japan", "japan", "japanese", "yen", "jpy", "ueda", "tokyo"]):
        currency = "JPY"
    elif any(has_whole_word(t, k) for k in ["rba", "australia", "australian", "aussie", "aud", "bullock"]):
        currency = "AUD"
    elif any(has_whole_word(t, k) for k in ["boc", "bank of canada", "canada", "canadian", "loonie", "cad", "macklem"]):
        currency = "CAD"
    elif any(has_whole_word(t, k) for k in ["snb", "swiss", "switzerland", "chf"]):
        currency = "CHF"
    elif any(has_whole_word(t, k) for k in ["gold", "xau", "bullion", "precious metal"]):
        currency = "XAU"

    bullish_kw = ["hike", "hawkish", "surge", "jump", "soar", "beat", "strong", "hot inflation", "higher rates", "rally", "tighten", "resilient"]
    bearish_kw = ["cut", "dovish", "drop", "fall", "plunge", "miss", "weak", "cool inflation", "slowdown", "recession", "ease", "slump", "insolvency", "deficit"]
    riskoff_kw = ["war", "conflict", "sanction", "tariff", "geopolitical", "crisis", "attack", "tension", "escalation", "missile", "strike"]

    bias = "NEUTRAL"
    impact = "HIGH" if any(has_whole_word(t, k) for k in ["rate", "inflation", "cpi", "pce", "gdp", "nfp", "payroll", "fed", "ecb", "boj", "boe", "powell", "lagarde", "ueda", "tariff", "war"]) else "MEDIUM"

    if any(has_whole_word(t, k) for k in riskoff_kw):
        bias = "RISK-OFF"
        impact = "HIGH"
    elif any(has_whole_word(t, k) for k in bullish_kw):
        bias = "BULLISH"
    elif any(has_whole_word(t, k) for k in bearish_kw):
        bias = "BEARISH"

    return currency, bias, impact

def parse_pubdate(pub_str):
    if not pub_str:
        return datetime.now(WIB)
    pub_str = pub_str.strip()
    formats = [
        "%a, %d %b %Y %H:%M:%S %z",
        "%a, %d %b %Y %H:%M:%S %Z",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%d %H:%M:%S"
    ]
    for fmt in formats:
        try:
            dt = datetime.strptime(pub_str, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(WIB)
        except Exception:
            continue
    return datetime.now(WIB)

def fetch_url(url, timeout=15):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
            "Accept": "application/rss+xml, application/xml, text/xml, application/json, */*"
        }
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()

def fetch_news():
    items = []
    seen_titles = set()
    now_wib = datetime.now(WIB)

    for source_name, url in RSS_FEEDS:
        try:
            raw = fetch_url(url)
            root = ET.fromstring(raw)
            for item in root.findall(".//item")[:15]:
                title_el = item.find("title")
                link_el = item.find("link")
                pub_el = item.find("pubDate")
                if title_el is None or not title_el.text:
                    continue
                title = re.sub(r'\s+', ' ', title_el.text).strip()
                key = title.lower()[:65]
                if key in seen_titles:
                    continue
                if not is_clean_macro(title):
                    continue
                seen_titles.add(key)

                dt_wib = parse_pubdate(pub_el.text if pub_el is not None else "")
                if dt_wib > now_wib + timedelta(hours=2):
                    dt_wib = now_wib

                currency, bias, impact = detect_currency_and_bias(title)
                months_id = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
                pub_formatted = f"{dt_wib.day:02d} {months_id[dt_wib.month - 1]}, {dt_wib.strftime('%H.%M')} WIB"

                items.append({
                    "source": source_name,
                    "title": title,
                    "link": link_el.text.strip() if link_el is not None and link_el.text else "",
                    "currency": currency,
                    "bias": bias,
                    "impact": impact,
                    "published_wib": pub_formatted,
                    "timestamp": int(dt_wib.timestamp() * 1000)
                })
        except Exception as e:
            print(f"Skip feed {source_name}: {e}")

    items.sort(key=lambda x: x["timestamp"], reverse=True)
    return items[:40]

def fetch_yahoo_quote(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=2d"
    raw = fetch_url(url, timeout=12)
    data = json.loads(raw.decode("utf-8"))
    meta = data["chart"]["result"][0]["meta"]
    price = float(meta.get("regularMarketPrice", 0))
    prev = float(meta.get("chartPreviousClose", price))
    chg_pct = ((price - prev) / prev * 100) if prev else 0.0
    return round(price, 3), round(chg_pct, 2)

def fetch_intermarket():
    now_str = datetime.now(WIB).strftime("%d %b %Y %H:%M WIB")
    symbols = {
        "DXY": ("DX-Y.NYB", 106.34, 0.22),
        "US10Y": ("^TNX", 5.024, 0.26),
        "XAU": ("XAUUSD=X", 3605.89, 0.15),
        "VIX": ("^VIX", 16.20, -6.63)
    }
    result = {"updated_wib": now_str}
    for key, (sym, fallback_p, fallback_c) in symbols.items():
        try:
            p, c = fetch_yahoo_quote(sym)
            result[key] = {"price": p, "change_pct": c}
        except Exception:
            result[key] = {"price": fallback_p, "change_pct": fallback_c}
    return result

def fetch_calendar():
    now_wib = datetime.now(WIB)
    month_key = now_wib.strftime("%Y-%m")
    cal_path = "data/calendar.json"
    existing = {}
    if os.path.exists(cal_path):
        try:
            with open(cal_path, "r", encoding="utf-8") as f:
                old_data = json.load(f)
                if old_data.get("month_key") == month_key:
                    for ev in old_data.get("events", []):
                        if ev.get("currency") and ev.get("title"):
                            ev_key = f"{ev.get('currency')}|{ev.get('title')}|{ev.get('date_key', '')}"
                            existing[ev_key] = ev
        except Exception:
            pass

    feed_urls = [
        "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
        "https://nfs.faireconomy.media/ff_calendar_nextweek.json"
    ]
    days_id = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
    months_id = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

    for url in feed_urls:
        try:
            raw = fetch_url(url, timeout=15)
            events = json.loads(raw.decode("utf-8"))
            for ev in events:
                if str(ev.get("impact", "")).lower() != "high":
                    continue
                curr = str(ev.get("country", "")).upper().strip()
                title = str(ev.get("title", "")).strip()
                date_raw = str(ev.get("date", "")).strip()
                if not curr or not title or not date_raw:
                    continue
                dt = datetime.fromisoformat(date_raw)
                dt_wib = dt.astimezone(WIB)
                if dt_wib.strftime("%Y-%m") != month_key:
                    continue
                date_key = dt_wib.strftime("%Y-%m-%d")
                ev_key = f"{curr}|{title}|{date_key}"
                time_wib = f"{days_id[dt_wib.weekday()]}, {dt_wib.day:02d} {months_id[dt_wib.month - 1]} • {dt_wib.strftime('%H:%M')} WIB"

                prev_act = existing.get(ev_key, {}).get("actual", "")
                new_act = str(ev.get("actual", "")).strip()
                final_act = new_act if new_act else prev_act

                existing[ev_key] = {
                    "currency": curr,
                    "title": title,
                    "impact": "High",
                    "previous": str(ev.get("previous", "")).strip() or "-",
                    "forecast": str(ev.get("forecast", "")).strip() or "-",
                    "actual": final_act,
                    "date_key": date_key,
                    "time_wib": time_wib,
                    "timestamp": int(dt_wib.timestamp() * 1000)
                }
        except Exception as e:
            print(f"Skip calendar url {url}: {e}")

    merged = sorted(existing.values(), key=lambda x: x.get("timestamp", 0))
    return {
        "month_key": month_key,
        "updated_wib": now_wib.strftime("%d %b %Y %H:%M WIB"),
        "events": merged
    }

def main():
    os.makedirs("data", exist_ok=True)
    now_str = datetime.now(WIB).strftime("%d %b %Y %H:%M WIB")

    news_items = fetch_news()
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump({"updated_wib": now_str, "items": news_items}, f, ensure_ascii=False, indent=2)

    intermarket = fetch_intermarket()
    with open("data/intermarket.json", "w", encoding="utf-8") as f:
        json.dump(intermarket, f, ensure_ascii=False, indent=2)

    calendar_data = fetch_calendar()
    with open("data/calendar.json", "w", encoding="utf-8") as f:
        json.dump(calendar_data, f, ensure_ascii=False, indent=2)

    rates_path = "data/rates.json"
    if not os.path.exists(rates_path):
        rates = {
            "updated_wib": now_str,
            "rates": {"USD": 4.50, "EUR": 3.15, "GBP": 4.75, "JPY": 0.25, "AUD": 4.35, "CAD": 3.25, "CHF": 0.50}
        }
        with open(rates_path, "w", encoding="utf-8") as f:
            json.dump(rates, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
