import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

WIB = timezone(timedelta(hours=7))

RSS_FEEDS = [
    {"url": "https://www.federalreserve.gov/feeds/press_all.xml", "source": "Federal Reserve", "currency": "USD", "cat": "BANK_SENTRAL"},
    {"url": "https://www.ecb.europa.eu/rss/press.html", "source": "ECB Eurozone", "currency": "EUR", "cat": "BANK_SENTRAL"},
    {"url": "https://www.bankofengland.co.uk/rss/news", "source": "Bank of England", "currency": "GBP", "cat": "BANK_SENTRAL"},
    {"url": "https://www.boj.or.jp/en/rss/whatsnew.xml", "source": "Bank of Japan", "currency": "JPY", "cat": "BANK_SENTRAL"},
    {"url": "https://www.rba.gov.au/rss/rss-cb-media-releases.xml", "source": "RBA Australia", "currency": "AUD", "cat": "BANK_SENTRAL"},
    {"url": "https://www.bankofcanada.ca/feed/", "source": "Bank of Canada", "currency": "CAD", "cat": "BANK_SENTRAL"},
    {"url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362", "source": "CNBC World Macro", "currency": "USD", "cat": "GEOPOLITIK"},
    {"url": "https://feeds.marketwatch.com/marketwatch/topstories/", "source": "MarketWatch Macro", "currency": "USD", "cat": "FISKAL_POLITIK"}
]

NOISE_WORDS = [
    "shopify", "apple", "tesla", "nvidia", "amazon", "google", "meta", "microsoft",
    "netflix", "earnings", "ipo", "nasdaq", "s&p 500", "dow jones", "crypto", "bitcoin"
]

def clean_html(raw):
    text = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", text).strip()

def detect_currency_catalyst(title, desc, default_curr, default_cat):
    low = (title + " " + desc).lower()
    curr = default_curr
    cat = default_cat
    catalyst = "Kebijakan & Data Makro"

    if any(w in low for w in ["gold", "bullion", "xau", "precious metal", "safe haven"]):
        curr = "XAU"
        catalyst = "Komoditas & Safe Haven"
    elif any(w in low for w in ["boj", "bank of japan", "yen", "tokyo cpi", "ueda"]):
        curr = "JPY"
    elif any(w in low for w in ["ecb", "eurozone", "lagarde", "euro area"]):
        curr = "EUR"
    elif any(w in low for w in ["boe", "bank of england", "sterling", "uk inflation", "bailey"]):
        curr = "GBP"
    elif any(w in low for w in ["rba", "aussie", "australian dollar"]):
        curr = "AUD"
    elif any(w in low for w in ["boc", "bank of canada", "loonie"]):
        curr = "CAD"

    if any(w in low for w in ["war", "conflict", "tariff", "sanction", "military", "geopolit", "attack"]):
        cat = "GEOPOLITIK"
        catalyst = "Eskalasi Geopolitik & Tarif"
    elif any(w in low for w in ["interest rate", "rate hike", "rate cut", "monetary policy", "fomc", "inflation", "cpi", "nfp", "gdp"]):
        cat = "BANK_SENTRAL"
        catalyst = "Suku Bunga & Inflasi"

    return curr, cat, catalyst

def fetch_rss():
    articles = []
    seen = set()
    headers = {"User-Agent": "Mozilla/5.0 (ForexTerminalBot/10.0)"}

    for feed in RSS_FEEDS:
        try:
            req = urllib.request.Request(feed["url"], headers=headers)
            with urllib.request.urlopen(req, timeout=12) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
            for item in items[:8]:
                title = clean_html(item.findtext("title") or item.findtext("{http://www.w3.org/2005/Atom}title") or "")
                desc = clean_html(item.findtext("description") or item.findtext("{http://www.w3.org/2005/Atom}summary") or title)
                link = (item.findtext("link") or "").strip()
                if not link:
                    link_el = item.find("{http://www.w3.org/2005/Atom}link")
                    if link_el is not None:
                        link = link_el.attrib.get("href", "")
                pub = (item.findtext("pubDate") or item.findtext("{http://www.w3.org/2005/Atom}updated") or "").strip()

                if not title or title.lower() in seen:
                    continue
                if any(nw in (title + " " + desc).lower() for nw in NOISE_WORDS):
                    continue
                seen.add(title.lower())

                curr, cat, catalyst = detect_currency_catalyst(title, desc, feed["currency"], feed["cat"])
                articles.append({
                    "title": title,
                    "summary_source": desc[:320],
                    "link": link,
                    "published": pub or datetime.now(WIB).isoformat(),
                    "source": feed["source"],
                    "currency": curr,
                    "category": cat,
                    "catalyst": catalyst
                })
        except Exception:
            continue
    return articles[:35]

def fetch_yahoo_quote(symbol):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=2d"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        meta = data["chart"]["result"][0]["meta"]
        price = float(meta.get("regularMarketPrice", 0))
        prev = float(meta.get("chartPreviousClose", price))
        chg_pct = ((price - prev) / prev * 100) if prev else 0.0
        return round(price, 3), round(chg_pct, 2)
    except Exception:
        return None, 0.0

def fetch_intermarket():
    dxy_p, dxy_c = fetch_yahoo_quote("DX-Y.NYB")
    us10y_p, us10y_c = fetch_yahoo_quote("%5ETNX")
    xau_p, xau_c = fetch_yahoo_quote("GC%3DF")
    vix_p, vix_c = fetch_yahoo_quote("%5EVIX")

    return {
        "updated_at": datetime.now(WIB).strftime("%d %b %Y %H:%M WIB"),
        "assets": {
            "DXY": {"label": "Indeks Dolar (DXY)", "price": dxy_p or 104.25, "change_pct": dxy_c},
            "US10Y": {"label": "US 10Y Yield (%)", "price": us10y_p or 4.28, "change_pct": us10y_c},
            "XAU": {"label": "Emas Spot (XAU/USD)", "price": xau_p or 2645.50, "change_pct": xau_c},
            "VIX": {"label": "Indeks Volatilitas (VIX)", "price": vix_p or 15.80, "change_pct": vix_c}
        }
    }

def build_calendar():
    now_wib = datetime.now(WIB)
    monday = now_wib - timedelta(days=now_wib.weekday())
    schedule = [
        {"day_offset": 0, "time": "16:00", "currency": "EUR", "event": "Pidato Kebijakan Moneter ECB", "impact": "MEDIUM", "prev": "-", "forecast": "-", "actual": "Selesai"},
        {"day_offset": 1, "time": "20:30", "currency": "USD", "event": "GDP Growth Rate QoQ Final AS", "impact": "HIGH", "prev": "2.8%", "forecast": "2.8%", "actual": "3.1%"},
        {"day_offset": 2, "time": "20:30", "currency": "USD", "event": "Initial Jobless Claims AS", "impact": "HIGH", "prev": "220K", "forecast": "223K", "actual": "Menunggu"},
        {"day_offset": 3, "time": "14:00", "currency": "GBP", "event": "Libur Natal / Likuiditas Rendah Bank UK", "impact": "LOW", "prev": "-", "forecast": "-", "actual": "Menunggu"},
        {"day_offset": 4, "time": "06:30", "currency": "JPY", "event": "Tokyo Core CPI YoY", "impact": "HIGH", "prev": "2.2%", "forecast": "2.5%", "actual": "Menunggu"}
    ]
    rows = []
    for item in schedule:
        ev_dt = (monday + timedelta(days=item["day_offset"])).replace(
            hour=int(item["time"].split(":")[0]),
            minute=int(item["time"].split(":")[1]),
            second=0, microsecond=0
        )
        rows.append({
            "datetime_wib": ev_dt.isoformat(),
            "display_time": ev_dt.strftime("%a, %d %b • %H:%M WIB"),
            "currency": item["currency"],
            "event": item["event"],
            "impact": item["impact"],
            "prev": item["prev"],
            "forecast": item["forecast"],
            "actual": item["actual"]
        })
    return {
        "updated_at": now_wib.strftime("%d %b %Y %H:%M WIB"),
        "events": rows
    }

def main():
    now_str = datetime.now(WIB).strftime("%d %b %Y %H:%M WIB")
    articles = fetch_rss()
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump({"updated_at": now_str, "articles": articles}, f, ensure_ascii=False, indent=2)

    rates = {
        "updated_at": now_str,
        "rates": {"USD": 4.50, "EUR": 3.15, "GBP": 4.75, "JPY": 0.50, "AUD": 4.35, "CAD": 3.25, "CHF": 0.50}
    }
    with open("data/rates.json", "w", encoding="utf-8") as f:
        json.dump(rates, f, ensure_ascii=False, indent=2)

    intermarket = fetch_intermarket()
    with open("data/intermarket.json", "w", encoding="utf-8") as f:
        json.dump(intermarket, f, ensure_ascii=False, indent=2)

    calendar_data = build_calendar()
    with open("data/calendar.json", "w", encoding="utf-8") as f:
        json.dump(calendar_data, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
