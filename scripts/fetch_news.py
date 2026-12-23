import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

WIB = timezone(timedelta(hours=7))
NOW_WIB = datetime.now(WIB)

RSS_SOURCES = [
    {"name": "Federal Reserve", "url": "https://www.federalreserve.gov/feeds/press_monetary.xml", "currency": "USD", "category": "BANK_SENTRAL", "catalyst": "Kebijakan The Fed"},
    {"name": "European Central Bank", "url": "https://www.ecb.europa.eu/rss/press.html", "currency": "EUR", "category": "BANK_SENTRAL", "catalyst": "Kebijakan ECB"},
    {"name": "Bank of England", "url": "https://www.bankofengland.co.uk/rss/news", "currency": "GBP", "category": "BANK_SENTRAL", "catalyst": "Kebijakan BoE"},
    {"name": "Bank of Japan", "url": "https://www.boj.or.jp/en/rss/whatsnew.xml", "currency": "JPY", "category": "BANK_SENTRAL", "catalyst": "Kebijakan BoJ"},
    {"name": "Reserve Bank of Australia", "url": "https://www.rba.gov.au/rss/rss-cb-media-releases.xml", "currency": "AUD", "category": "BANK_SENTRAL", "catalyst": "Kebijakan RBA"},
    {"name": "Bank of Canada", "url": "https://www.bankofcanada.ca/content_type/press-releases/feed/", "currency": "CAD", "category": "BANK_SENTRAL", "catalyst": "Kebijakan BoC"},
    {"name": "CNBC World Economy", "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362", "currency": "USD", "category": "GEOPOLITIK", "catalyst": "Geopolitik & Global"},
    {"name": "MarketWatch Economy", "url": "https://feeds.content.dowjones.io/public/rss/mw_realtimeheadlines", "currency": "USD", "category": "FISKAL_POLITIK", "catalyst": "Makro & Fiskal AS"}
]

NOISE_BLOCKLIST = [
    "spacex", "starship", "rocket", "nasa", "boeing", "airbus", "disney", "netflix",
    "apple", "tesla", "nvidia", "microsoft", "google", "alphabet", "amazon", "meta",
    "shopify", "uber", "lyft", "spotify", "starbucks", "walmart", "target", "nike",
    "earnings", "quarterly results", "ipo", "stock split", "dividend", "share buyback",
    "ceo steps down", "box office", "video game", "playstation", "xbox", "nintendo"
]

DAY_NAMES_ID = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
MONTH_NAMES_ID = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def fetch_url(url, timeout=15):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json, application/xml, text/xml, */*"
        }
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def clean_html(text):
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def is_noise(title, desc):
    combined = f"{title} {desc}".lower()
    for word in NOISE_BLOCKLIST:
        if re.search(r"\b" + re.escape(word) + r"\b", combined):
            return True
    return False


def infer_currency_and_category(title, desc, default_curr, default_cat):
    text = f"{title} {desc}".lower()
    geo_words = ["war", "missile", "sanction", "tariff", "conflict", "military", "opec", "oil", "middle east", "iran", "israel", "russia", "ukraine", "china", "taiwan"]
    if any(re.search(r"\b" + re.escape(w) + r"\b", text) for w in geo_words):
        if any(w in text for w in ["gold", "bullion", "safe haven", "war", "missile", "middle east", "iran", "israel"]):
            return "XAU", "GEOPOLITIK", "Geopolitik & Safe Haven"
        return default_curr, "GEOPOLITIK", "Geopolitik & Perdagangan"

    if re.search(r"\b(ecb|eurozone|euro area|lagarde)\b", text):
        return "EUR", default_cat, "Kebijakan ECB"
    if re.search(r"\b(boe|bank of england|uk inflation|britain)\b", text):
        return "GBP", default_cat, "Kebijakan BoE"
    if re.search(r"\b(boj|bank of japan|yen|ueda)\b", text):
        return "JPY", default_cat, "Kebijakan BoJ"
    if re.search(r"\b(rba|australia|aussie)\b", text):
        return "AUD", default_cat, "Kebijakan RBA"
    if re.search(r"\b(boc|bank of canada|loonie)\b", text):
        return "CAD", default_cat, "Kebijakan BoC"
    if re.search(r"\b(gold|xau|bullion)\b", text):
        return "XAU", "GEOPOLITIK", "Sentimen Emas Spot"
    return default_curr, default_cat, "Kebijakan & Makro"


def fetch_news():
    articles = []
    seen_titles = set()

    for src in RSS_SOURCES:
        try:
            xml_data = fetch_url(src["url"])
            root = ET.fromstring(xml_data)
            items = root.findall(".//item")
            if not items:
                items = root.findall(".//{http://www.w3.org/2005/Atom}entry")

            for item in items[:10]:
                title_el = item.find("title")
                if title_el is None:
                    title_el = item.find("{http://www.w3.org/2005/Atom}title")
                title = clean_html(title_el.text if title_el is not None else "")
                if not title or title.lower() in seen_titles:
                    continue

                desc_el = item.find("description")
                if desc_el is None:
                    desc_el = item.find("{http://www.w3.org/2005/Atom}summary")
                desc = clean_html(desc_el.text if desc_el is not None else "")

                if is_noise(title, desc):
                    continue

                link_el = item.find("link")
                if link_el is None:
                    link_el = item.find("{http://www.w3.org/2005/Atom}link")
                link = ""
                if link_el is not None:
                    link = link_el.attrib.get("href", "") or (link_el.text or "").strip()

                pub_el = item.find("pubDate")
                if pub_el is None:
                    pub_el = item.find("{http://www.w3.org/2005/Atom}updated")
                pub_raw = (pub_el.text or "").strip() if pub_el is not None else ""

                pub_iso = NOW_WIB.isoformat()
                if pub_raw:
                    try:
                        dt = parsedate_to_datetime(pub_raw)
                        if dt.tzinfo is None:
                            dt = dt.replace(tzinfo=timezone.utc)
                        pub_iso = dt.astimezone(WIB).isoformat()
                    except Exception:
                        try:
                            dt = datetime.fromisoformat(pub_raw.replace("Z", "+00:00"))
                            pub_iso = dt.astimezone(WIB).isoformat()
                        except Exception:
                            pass

                curr, cat, catalyst = infer_currency_and_category(title, desc, src["currency"], src["category"])
                seen_titles.add(title.lower())
                articles.append({
                    "source": src["name"],
                    "title": title,
                    "summary_source": desc[:260] if desc else title,
                    "currency": curr,
                    "category": cat,
                    "catalyst": catalyst,
                    "published": pub_iso,
                    "link": link
                })
        except Exception as e:
            print(f"[WARN] Gagal RSS {src['name']}: {e}")

    articles.sort(key=lambda x: x.get("published", ""), reverse=True)
    return articles[:45]


def fetch_intermarket():
    symbols = {
        "DXY": "DX-Y.NYB",
        "US10Y": "^TNX",
        "XAU": "XAUUSD=X",
        "VIX": "^VIX"
    }
    fallback = {
        "DXY": {"price": 106.13, "change_pct": 0.0},
        "US10Y": {"price": 5.01, "change_pct": 0.0},
        "XAU": {"price": 3605.89, "change_pct": 0.0},
        "VIX": {"price": 17.35, "change_pct": 0.0}
    }
    quotes = {}
    for key, sym in symbols.items():
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&range=2d"
            raw = fetch_url(url, timeout=12)
            data = json.loads(raw)
            meta = data["chart"]["result"][0]["meta"]
            price = float(meta.get("regularMarketPrice") or 0)
            prev = float(meta.get("chartPreviousClose") or meta.get("previousClose") or price)
            chg = ((price - prev) / prev * 100.0) if prev else 0.0
            if price > 0:
                quotes[key] = {
                    "price": round(price, 3 if key in ("DXY", "US10Y") else 2),
                    "change_pct": round(chg, 2)
                }
            else:
                quotes[key] = fallback[key]
        except Exception as e:
            print(f"[WARN] Gagal Yahoo {sym}: {e}")
            quotes[key] = fallback[key]

    return {
        "updated_at": NOW_WIB.strftime("%d %b %Y %H:%M WIB"),
        "source": "Spot XAUUSD=X & Yahoo Intermarket",
        "quotes": quotes
    }


def format_wib_label(dt_wib):
    day_str = DAY_NAMES_ID[dt_wib.weekday()]
    mon_str = MONTH_NAMES_ID[dt_wib.month]
    return f"{day_str}, {dt_wib.day:02d} {mon_str} • {dt_wib.strftime('%H:%M')} WIB"


def fetch_monthly_high_impact_calendar():
    month_key = NOW_WIB.strftime("%Y-%m")
    month_label = NOW_WIB.strftime("%B %Y")
    cal_path = "data/calendar.json"

    existing_events = {}
    if os.path.exists(cal_path):
        try:
            with open(cal_path, "r", encoding="utf-8") as f:
                old_data = json.load(f)
            if old_data.get("month_key") == month_key:
                for ev in old_data.get("events", []):
                    if ev.get("impact") == "High" and ev.get("id"):
                        existing_events[ev["id"]] = ev
        except Exception:
            pass

    feed_urls = [
        "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
        "https://nfs.faireconomy.media/ff_calendar_nextweek.json"
    ]

    for url in feed_urls:
        try:
            raw = fetch_url(url, timeout=15)
            items = json.loads(raw)
            for item in items:
                if str(item.get("impact", "")).strip().lower() != "high":
                    continue
                date_str = str(item.get("date", "")).strip()
                if not date_str:
                    continue
                try:
                    dt = datetime.fromisoformat(date_str)
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone(timedelta(hours=-5)))
                    dt_wib = dt.astimezone(WIB)
                except Exception:
                    continue

                if dt_wib.strftime("%Y-%m") != month_key:
                    continue

                curr = str(item.get("country", "USD")).strip().upper()
                title = str(item.get("title", "")).strip()
                ev_id = f"{dt_wib.strftime('%Y%m%d_%H%M')}_{curr}_{re.sub(r'[^a-zA-Z0-9]', '', title)[:24]}"
                wib_formatted = format_wib_label(dt_wib)

                existing_events[ev_id] = {
                    "id": ev_id,
                    "datetime": dt_wib.isoformat(),
                    "time_wib": wib_formatted,
                    "time": wib_formatted,
                    "currency": curr,
                    "impact": "High",
                    "event": title,
                    "previous": str(item.get("previous") or "-").strip() or "-",
                    "forecast": str(item.get("forecast") or "-").strip() or "-",
                    "actual": str(item.get("actual") or "").strip()
                }
        except Exception as e:
            print(f"[WARN] Gagal kalender {url}: {e}")

    # Pastikan semua event lama bulan ini juga punya time_wib yang rapi
    cleaned_events = []
    for ev in existing_events.values():
        if not ev.get("time_wib") or ev.get("time_wib") == "-":
            try:
                dt_wib = datetime.fromisoformat(ev["datetime"]).astimezone(WIB)
                ev["time_wib"] = format_wib_label(dt_wib)
                ev["time"] = ev["time_wib"]
            except Exception:
                ev["time_wib"] = NOW_WIB.strftime("%d %b • %H:%M WIB")
                ev["time"] = ev["time_wib"]
        cleaned_events.append(ev)

    cleaned_events.sort(key=lambda x: x.get("datetime", ""))

    return {
        "updated_at": NOW_WIB.strftime("%d %b %Y %H:%M WIB"),
        "month_key": month_key,
        "month_label": month_label,
        "filter": "High Impact Only",
        "events": cleaned_events
    }


def update_rates(articles):
    rates_path = "data/rates.json"
    rates = {
        "USD": 4.50,
        "EUR": 3.15,
        "GBP": 4.75,
        "JPY": 0.50,
        "AUD": 4.35,
        "CAD": 3.25,
        "CHF": 0.50
    }
    if os.path.exists(rates_path):
        try:
            with open(rates_path, "r", encoding="utf-8") as f:
                old_r = json.load(f)
            if isinstance(old_r.get("rates"), dict):
                rates.update(old_r["rates"])
        except Exception:
            pass

    for art in articles:
        if art.get("category") != "BANK_SENTRAL":
            continue
        txt = f"{art.get('title', '')} {art.get('summary_source', '')}".lower()
        curr = art.get("currency")
        if curr in rates:
            m = re.search(r"(?:rate|interest rate|policy rate|target range)[^0-9]{0,25}(\d+\.\d+)\s*%", txt)
            if m:
                val = float(m.group(1))
                if 0.0 <= val <= 15.0:
                    rates[curr] = round(val, 2)

    return {
        "updated_at": NOW_WIB.strftime("%d %b %Y %H:%M WIB"),
        "source": "Central Bank Official Policy Sync",
        "rates": rates
    }


def main():
    os.makedirs("data", exist_ok=True)
    articles = fetch_news()
    news_payload = {
        "updated_at": NOW_WIB.strftime("%d %b %Y %H:%M WIB"),
        "total": len(articles),
        "articles": articles
    }
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump(news_payload, f, ensure_ascii=False, indent=2)

    intermarket_payload = fetch_intermarket()
    with open("data/intermarket.json", "w", encoding="utf-8") as f:
        json.dump(intermarket_payload, f, ensure_ascii=False, indent=2)

    calendar_payload = fetch_monthly_high_impact_calendar()
    with open("data/calendar.json", "w", encoding="utf-8") as f:
        json.dump(calendar_payload, f, ensure_ascii=False, indent=2)

    rates_payload = update_rates(articles)
    with open("data/rates.json", "w", encoding="utf-8") as f:
        json.dump(rates_payload, f, ensure_ascii=False, indent=2)

    print("Sync v12.2 selesai:", len(articles), "berita,", len(calendar_payload["events"]), "event High Impact.")


if __name__ == "__main__":
    main()
