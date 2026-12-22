import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

WIB = timezone(timedelta(hours=7))

RSS_SOURCES = [
    {"name": "Federal Reserve Official", "url": "https://www.federalreserve.gov/feeds/press_all.xml", "default_curr": "USD", "default_cat": "BANK_SENTRAL"},
    {"name": "ECB Press Releases", "url": "https://www.ecb.europa.eu/rss/press.html", "default_curr": "EUR", "default_cat": "BANK_SENTRAL"},
    {"name": "FXStreet Fundamental News", "url": "https://www.fxstreet.com/rss/news", "default_curr": "USD", "default_cat": "BANK_SENTRAL"},
    {"name": "CNBC Economy & Central Banks", "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258", "default_curr": "USD", "default_cat": "FISKAL_POLITIK"}
]

STOCK_NOISE_WORDS = [
    "shopify", "nvidia", "apple", "tesla", "netflix", "amazon", "meta", "microsoft",
    "e-commerce", "software stock", "ipo", "earnings per share", "meme stock", "biotech"
]

MACRO_ALLOW_WORDS = [
    "fed", "fomc", "powell", "ecb", "lagarde", "boe", "bailey", "boj", "ueda",
    "rba", "boc", "snb", "interest rate", "rate hike", "rate cut", "monetary policy",
    "inflation", "cpi", "pce", "gdp", "nfp", "nonfarm", "payroll", "unemployment",
    "pmi", "retail sales", "treasury", "bond yield", "tariff", "sanction", "geopolitic",
    "war", "conflict", "oil", "opec", "gold", "xau", "dollar", "euro", "yen", "sterling",
    "central bank", "fiscal", "debt ceiling", "shutdown", "recession", "liquidity"
]

def has_word(text, words):
    for w in words:
        if re.search(r"\b" + re.escape(w) + r"\b", text):
            return True
    return False

def classify_article(title, summary, default_curr, default_cat):
    combined = f"{title} {summary}".lower()

    if any(noise in combined for noise in STOCK_NOISE_WORDS):
        return None

    if default_curr == "USD" and "Official" not in title and not has_word(combined, MACRO_ALLOW_WORDS):
        if "Federal Reserve" not in title and "ECB" not in title:
            return None

    curr = default_curr
    if has_word(combined, ["ecb", "eurozone", "lagarde", "eur/usd", "euro"]):
        curr = "EUR"
    elif has_word(combined, ["boe", "bank of england", "uk", "sterling", "gbp", "bailey"]):
        curr = "GBP"
    elif has_word(combined, ["boj", "bank of japan", "yen", "jpy", "ueda", "tokyo"]):
        curr = "JPY"
    elif has_word(combined, ["gold", "xau", "xau/usd", "bullion"]):
        curr = "XAU"
    elif has_word(combined, ["rba", "australia", "aud"]):
        curr = "AUD"
    elif has_word(combined, ["boc", "bank of canada", "cad", "loonie"]):
        curr = "CAD"
    elif has_word(combined, ["fed", "fomc", "powell", "us", "dollar", "usd", "treasury"]):
        curr = "USD"

    cat = default_cat
    catalyst = "Kebijakan Moneter & Bank Sentral"
    if has_word(combined, ["war", "conflict", "sanction", "tariff", "military", "geopolitic", "opec", "attack"]):
        cat = "GEOPOLITIK"
        catalyst = "Geopolitik, Konflik & Tarif Dagang"
    elif has_word(combined, ["inflation", "cpi", "pce", "gdp", "nfp", "payroll", "unemployment", "pmi", "retail sales", "fiscal", "debt"]):
        cat = "FISKAL_POLITIK"
        catalyst = "Data Makroekonomi & Kebijakan Fiskal"

    return curr, cat, catalyst

def fetch_rss():
    articles = []
    seen_titles = set()
    headers = {"User-Agent": "Mozilla/5.0 (ForexFundamentalBot/7.0)"}

    for src in RSS_SOURCES:
        try:
            req = urllib.request.Request(src["url"], headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            items = root.findall(".//item")
            for item in items[:15]:
                title_el = item.find("title")
                link_el = item.find("link")
                desc_el = item.find("description")
                pub_el = item.find("pubDate")

                title = (title_el.text or "").strip() if title_el is not None else ""
                if not title or title.lower() in seen_titles:
                    continue

                raw_desc = (desc_el.text or "").strip() if desc_el is not None else ""
                clean_desc = re.sub(r"<[^>]+>", "", raw_desc).strip()
                link = (link_el.text or "").strip() if link_el is not None else ""
                published = (pub_el.text or "").strip() if pub_el is not None else datetime.now(WIB).isoformat()

                classified = classify_article(title, clean_desc, src["default_curr"], src["default_cat"])
                if classified is None:
                    continue

                curr, cat, catalyst = classified
                seen_titles.add(title.lower())
                articles.append({
                    "source": src["name"],
                    "title": title,
                    "summary_source": clean_desc if clean_desc else title,
                    "link": link,
                    "published": published,
                    "currency": curr,
                    "category": cat,
                    "catalyst": catalyst
                })
        except Exception as e:
            print(f"Error fetching {src['name']}: {e}")

    now_wib = datetime.now(WIB).strftime("%d %b %Y %H:%M WIB")
    output = {
        "updated_at": now_wib,
        "total": len(articles),
        "articles": articles[:25]
    }
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    rates_payload = {
        "updated_at": now_wib,
        "source": "Central Bank Policy Benchmark Sync",
        "rates": {
            "USD": 4.50,
            "EUR": 3.15,
            "GBP": 4.75,
            "JPY": 0.50,
            "AUD": 4.35,
            "CAD": 3.25,
            "CHF": 0.50
        }
    }
    with open("data/rates.json", "w", encoding="utf-8") as f:
        json.dump(rates_payload, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    fetch_rss()
