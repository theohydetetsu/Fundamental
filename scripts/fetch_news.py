import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

RSS_SOURCES = [
    ("Federal Reserve Official", "https://www.federalreserve.gov/feeds/press_all.xml"),
    ("ECB Press Releases", "https://www.ecb.europa.eu/rss/press.html"),
    ("FXStreet Forex & Central Banks", "https://www.fxstreet.com/rss/news"),
    ("CNBC World & Geopolitics", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362"),
    ("CNBC Global Economy", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258")
]

def clean_html(raw_html):
    cleanr = re.compile("<.*?>")
    text = re.sub(cleanr, "", raw_html or "")
    return " ".join(text.split()).strip()

def translate_to_id(text):
    if not text:
        return ""
    try:
        q = urllib.parse.quote(text[:450])
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=id&dt=t&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return "".join(part[0] for part in data[0] if part[0])
    except Exception:
        return text

def classify_article(text, source_name):
    t = text.lower()
    src = source_name.lower()

    currency = "USD"
    if "ecb" in src or any(k in t for k in ["ecb", "euro", "germany", "france", "eur/", "lagarde"]):
        currency = "EUR"
    elif any(k in t for k in ["boe", "uk ", "britain", "sterling", "gbp/", "bank of england"]):
        currency = "GBP"
    elif any(k in t for k in ["boj", "japan", "yen", "tokyo", "jpy", "bank of japan"]):
        currency = "JPY"
    elif any(k in t for k in ["gold", "xau", "war", "geopolitic", "conflict", "sanction", "middle east", "iran", "israel", "ukraine", "russia"]):
        currency = "XAU"
    elif any(k in t for k in ["rba", "australia", "aud/"]):
        currency = "AUD"
    elif any(k in t for k in ["boc", "canada", "cad"]):
        currency = "CAD"

    category = "FISKAL_POLITIK"
    catalyst = "Kebijakan Fiskal & Anggaran"

    if "federal reserve" in src or "ecb" in src or any(k in t for k in ["fed", "ecb", "boe", "boj", "central bank", "interest rate", "inflation", "cpi", "monetary", "powell", "lagarde"]):
        category = "BANK_SENTRAL"
        catalyst = "Kebijakan Moneter & Bank Sentral"
    elif any(k in t for k in ["war", "tariff", "sanction", "geopolitic", "conflict", "military", "middle east", "trade"]):
        category = "GEOPOLITIK"
        catalyst = "Geopolitik, Konflik & Tarif Dagang"
    elif any(k in t for k in ["election", "parliament", "minister", "coalition", "senate", "congress", "president"]):
        category = "FISKAL_POLITIK"
        catalyst = "Stabilitas Pemerintahan & Pemilu"

    return currency, category, catalyst

def fetch_rss():
    articles = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    for source_name, url in RSS_SOURCES:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            items = root.findall(".//item")[:5]
            for item in items:
                title = clean_html(item.findtext("title"))
                desc = clean_html(item.findtext("description"))
                pub_date = clean_html(item.findtext("pubDate"))
                link = clean_html(item.findtext("link"))
                if not title:
                    continue
                currency, category, catalyst = classify_article(f"{title} {desc}", source_name)
                title_id = translate_to_id(title)
                desc_id = translate_to_id(desc if desc else title)
                articles.append({
                    "title": title,
                    "title_id": title_id,
                    "summary_source": desc if desc else title,
                    "summary_id": desc_id,
                    "published": pub_date,
                    "source": source_name,
                    "currency": currency,
                    "category": category,
                    "catalyst": catalyst,
                    "link": link
                })
        except Exception as e:
            print(f"Gagal mengambil {source_name}: {e}")

    wib = timezone(timedelta(hours=7))
    now_str = datetime.now(wib).strftime("%d %b %Y %H:%M WIB")

    os.makedirs("data", exist_ok=True)
    output = {
        "updated_at": now_str,
        "total": len(articles),
        "articles": articles[:25]
    }
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"Berhasil memperbarui & menerjemahkan {len(output['articles'])} berita pada {now_str}")

if __name__ == "__main__":
    fetch_rss()
