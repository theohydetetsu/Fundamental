import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

WIB = timezone(timedelta(hours=7))

RSS_FEEDS = [
    ("Federal Reserve", "USD", "https://www.federalreserve.gov/feeds/press_monetary.xml"),
    ("ECB", "EUR", "https://www.ecb.europa.eu/rss/press.html"),
    ("Bank of England", "GBP", "https://www.bankofengland.co.uk/rss/news"),
    ("Bank of Japan", "JPY", "https://www.boj.or.jp/en/rss/whatsnew.xml"),
    ("RBA", "AUD", "https://www.rba.gov.au/rss/rss-cb-media-releases.xml"),
    ("Bank of Canada", "CAD", "https://www.bankofcanada.ca/content_type/press-releases/feed/"),
    ("CNBC Economy", "USD", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258"),
    ("MarketWatch Macro", "USD", "https://feeds.content.dowjones.io/public/rss/mw_topstories")
]

NOISE_KEYWORDS = [
    "spacex", "starship", "rocket", "nasa", "boeing", "airbus", "disney", "netflix",
    "apple", "iphone", "tesla", "nvidia", "microsoft", "amazon", "google", "meta",
    "shopify", "bitcoin", "crypto", "ethereum", "solana", "dogecoin", "stock stories",
    "swiss alps", "wealthy", "luxury homes", "insurers", "nfl", "nba", "football", "movie"
]

COUNTRY_MAP = {
    "United States": "USD",
    "Euro Area": "EUR",
    "Germany": "EUR",
    "France": "EUR",
    "Italy": "EUR",
    "Spain": "EUR",
    "United Kingdom": "GBP",
    "Japan": "JPY",
    "Australia": "AUD",
    "Canada": "CAD",
    "Switzerland": "CHF",
    "New Zealand": "NZD"
}

HARI_ID = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
BULAN_ID = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

def fetch_url(url, timeout=15):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7"
        }
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def format_wib_parts(dt_wib):
    hari = HARI_ID[dt_wib.weekday()]
    bln = BULAN_ID[dt_wib.month]
    date_str = f"{hari}, {dt_wib.day} {bln}"
    time_str = f"{dt_wib.hour:02d}:{dt_wib.minute:02d} WIB"
    return date_str, time_str, f"{date_str} • {time_str}"

def fetch_intermarket():
    symbols = {
        "DXY": ("DX-Y.NYB", 106.10),
        "US10Y": ("^TNX", 4.55),
        "VIX": ("^VIX", 16.50)
    }
    now_wib = datetime.now(WIB)
    result = {
        "updated_wib": now_wib.strftime("%d %b %Y %H:%M WIB"),
        "assets": {}
    }
    for key, (sym, fallback) in symbols.items():
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&range=2d"
            raw = fetch_url(url, timeout=10)
            data = json.loads(raw)
            meta = data["chart"]["result"][0]["meta"]
            price = float(meta.get("regularMarketPrice", fallback))
            prev = float(meta.get("chartPreviousClose", price))
            chg = ((price - prev) / prev * 100.0) if prev else 0.0
            result["assets"][key] = {
                "price": round(price, 3 if key == "US10Y" else 2),
                "change_pct": round(chg, 2)
            }
        except Exception:
            result["assets"][key] = {"price": fallback, "change_pct": 0.0}
    return result

def fetch_tradingeconomics_calendar():
    now_wib = datetime.now(WIB)
    month_key = now_wib.strftime("%Y-%m")
    cal_file = "data/calendar.json"
    existing = {}
    if os.path.exists(cal_file):
        try:
            with open(cal_file, "r", encoding="utf-8") as f:
                old_data = json.load(f)
                if old_data.get("month_key") == month_key:
                    for item in old_data.get("events", []):
                        existing[item.get("id", "")] = item
        except Exception:
            pass

    scraped_events = []
    try:
        html = fetch_url("https://tradingeconomics.com/calendar", timeout=18)
        rows = re.findall(r'<tr[^>]*data-event="([^"]*)"[^>]*>(.*?)</tr>', html, re.S | re.I)
        for event_name, row_html in rows:
            # Check high impact (te-importance-3 or calendar-item-importance-3)
            if not re.search(r'(importance-3|te-high|color:\s*#d9534f|background-color:\s*#d9534f)', row_html, re.I):
                continue
            country_m = re.search(r'data-country="([^"]+)"', row_html, re.I)
            country = country_m.group(1).strip() if country_m else ""
            ccy = COUNTRY_MAP.get(country, "")
            if not ccy:
                continue

            date_m = re.search(r'data-date="([^"]+)"', row_html, re.I)
            dt_wib = now_wib
            if date_m:
                raw_dt = date_m.group(1).strip()
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"):
                    try:
                        dt_utc = datetime.strptime(raw_dt[:19], fmt).replace(tzinfo=timezone.utc)
                        dt_wib = dt_utc.astimezone(WIB)
                        break
                    except Exception:
                        pass

            # Extract actual, previous, forecast values
            act_m = re.search(r'id="actual"[^>]*>(.*?)</td>', row_html, re.S | re.I)
            prev_m = re.search(r'id="previous"[^>]*>(.*?)</td>', row_html, re.S | re.I)
            fcst_m = re.search(r'id="(?:consensus|forecast)"[^>]*>(.*?)</td>', row_html, re.S | re.I)

            clean_tag = lambda m: re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ""
            actual_val = clean_tag(act_m)
            prev_val = clean_tag(prev_m) or "-"
            fcst_val = clean_tag(fcst_m) or "-"

            date_str, time_str, full_wib = format_wib_parts(dt_wib)
            ev_id = f"{dt_wib.strftime('%Y%m%d')}_{ccy}_{re.sub(r'[^a-zA-Z0-9]', '', event_name)[:24]}"
            scraped_events.append({
                "id": ev_id,
                "currency": ccy,
                "title": event_name.strip(),
                "impact": "High",
                "date_wib": date_str,
                "time_only_wib": time_str,
                "time_wib": full_wib,
                "timestamp": int(dt_wib.timestamp() * 1000),
                "previous": prev_val,
                "forecast": fcst_val,
                "actual": actual_val,
                "source": "TradingEconomics"
            })
    except Exception:
        pass

    # Fallback/supplement from Faireconomy JSON if TE blocks cloud IP
    if not scraped_events:
        for feed_url in [
            "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
            "https://nfs.faireconomy.media/ff_calendar_nextweek.json"
        ]:
            try:
                raw_json = fetch_url(feed_url, timeout=12)
                items = json.loads(raw_json)
                for it in items:
                    if str(it.get("impact", "")).lower() != "high":
                        continue
                    ccy = str(it.get("country", "")).upper()
                    if ccy not in ["USD", "EUR", "GBP", "JPY", "AUD", "CAD", "CHF", "NZD"]:
                        continue
                    raw_date = it.get("date", "")
                    try:
                        dt_obj = datetime.fromisoformat(raw_date).astimezone(WIB)
                    except Exception:
                        dt_obj = now_wib
                    date_str, time_str, full_wib = format_wib_parts(dt_obj)
                    title = str(it.get("title", "")).strip()
                    ev_id = f"{dt_obj.strftime('%Y%m%d')}_{ccy}_{re.sub(r'[^a-zA-Z0-9]', '', title)[:24]}"
                    scraped_events.append({
                        "id": ev_id,
                        "currency": ccy,
                        "title": title,
                        "impact": "High",
                        "date_wib": date_str,
                        "time_only_wib": time_str,
                        "time_wib": full_wib,
                        "timestamp": int(dt_obj.timestamp() * 1000),
                        "previous": str(it.get("previous") or "-"),
                        "forecast": str(it.get("forecast") or "-"),
                        "actual": str(it.get("actual") or ""),
                        "source": "TradingEconomics / Global Feed"
                    })
            except Exception:
                pass

    for ev in scraped_events:
        if ev["id"] in existing and not ev["actual"]:
            ev["actual"] = existing[ev["id"]].get("actual", "")
        existing[ev["id"]] = ev

    merged = sorted(existing.values(), key=lambda x: x.get("timestamp", 0))
    return {
        "month_key": month_key,
        "month_label": f"{BULAN_ID[now_wib.month].upper()} {now_wib.year}",
        "updated_wib": now_wib.strftime("%d %b %Y %H:%M WIB"),
        "events": merged
    }

def is_noise(title):
    low = title.lower()
    return any(k in low for k in NOISE_KEYWORDS)

def fetch_news():
    now_wib = datetime.now(WIB)
    all_news = []
    seen = set()
    for src, default_ccy, url in RSS_FEEDS:
        try:
            xml_text = fetch_url(url, timeout=12)
            root = ET.fromstring(xml_text)
            for item in root.findall(".//item")[:10]:
                title_el = item.find("title")
                link_el = item.find("link")
                pub_el = item.find("pubDate")
                if title_el is None or not title_el.text:
                    continue
                title = title_el.text.strip()
                if is_noise(title) or title.lower() in seen:
                    continue
                seen.add(title.lower())
                link = link_el.text.strip() if (link_el is not None and link_el.text) else "https://tradingeconomics.com/stream"
                pub_str = pub_el.text.strip() if (pub_el is not None and pub_el.text) else ""
                dt_wib = now_wib
                if pub_str:
                    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S GMT", "%Y-%m-%dT%H:%M:%SZ"):
                        try:
                            parsed = datetime.strptime(pub_str, fmt)
                            if parsed.tzinfo is None:
                                parsed = parsed.replace(tzinfo=timezone.utc)
                            dt_wib = parsed.astimezone(WIB)
                            break
                        except Exception:
                            pass
                _, _, full_wib = format_wib_parts(dt_wib)
                all_news.append({
                    "title": title,
                    "source": src,
                    "currency": default_ccy,
                    "link": link,
                    "published_wib": full_wib,
                    "timestamp": int(dt_wib.timestamp() * 1000)
                })
        except Exception:
            pass
    all_news.sort(key=lambda x: x.get("timestamp", 0), reverse=True)
    return {
        "updated_wib": now_wib.strftime("%d %b %Y %H:%M WIB"),
        "articles": all_news[:35]
    }

def main():
    os.makedirs("data", exist_ok=True)
    with open("data/intermarket.json", "w", encoding="utf-8") as f:
        json.dump(fetch_intermarket(), f, indent=2, ensure_ascii=False)
    with open("data/calendar.json", "w", encoding="utf-8") as f:
        json.dump(fetch_tradingeconomics_calendar(), f, indent=2, ensure_ascii=False)
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump(fetch_news(), f, indent=2, ensure_ascii=False)
    rates = {
        "updated_wib": datetime.now(WIB).strftime("%d %b %Y %H:%M WIB"),
        "rates": {"USD": 4.50, "EUR": 3.15, "GBP": 4.75, "JPY": 0.50, "AUD": 4.35, "CAD": 3.25, "CHF": 0.50}
    }
    with open("data/rates.json", "w", encoding="utf-8") as f:
        json.dump(rates, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    main()
