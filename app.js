let loadedNewsItems = [];
let currentSelectedLink = "";

const bullishKeywords = [
    "naik", "kenaikan", "hawkish", "pertumbuhan", "surplus", "stabil", "penguatan",
    "ekspansi", "meningkat", "ketat", "bertahan", "optimis", "investasi",
    "hike", "growth", "strong", "surge", "rally", "tightening", "beat", "higher", "gain", "resilient", "ceasefire", "deal"
];

const bearishKeywords = [
    "turun", "pemangkasan", "dovish", "defisit", "utang", "krisis", "ketidakpastian",
    "sanksi", "tarif", "konflik", "melambat", "resesi", "mosi tidak percaya", "intervensi",
    "cut", "drop", "fall", "weak", "deficit", "debt", "crisis", "uncertainty", "sanction", "tariff", "war", "attack", "missile", "slowdown", "recession"
];

const pairRecommendations = {
    "USD": "EUR/USD, GBP/USD, USD/JPY, XAU/USD",
    "EUR": "EUR/USD, EUR/GBP, EUR/JPY",
    "GBP": "GBP/USD, EUR/GBP, GBP/JPY",
    "JPY": "USD/JPY, EUR/JPY, GBP/JPY, AUD/JPY",
    "XAU": "XAU/USD (Gold), USD/CHF, USD/JPY",
    "AUD": "AUD/USD, AUD/JPY, AUD/NZD",
    "CAD": "USD/CAD, CAD/JPY",
    "CHF": "USD/CHF, EUR/CHF"
};

function updateSessionWIB() {
    const now = new Date();
    const utcHours = now.getUTCHours();
    const wibHours = (utcHours + 7) % 24;
    let session = "Sesi Sydney / Pasifik (Volatilitas Rendah)";

    if (wibHours >= 7 && wibHours < 14) {
        session = "Sesi Tokyo / Asia (Fokus JPY, AUD, NZD)";
    } else if (wibHours >= 14 && wibHours < 19) {
        session = "Sesi London / Eropa (Fokus EUR, GBP, CHF)";
    } else if (wibHours >= 19 && wibHours < 23) {
        session = "Overlap London - New York (Volatilitas Tertinggi)";
    } else if (wibHours >= 23 || wibHours < 4) {
        session = "Sesi New York / Amerika (Fokus USD, CAD, XAU)";
    }

    document.getElementById("activeSessionWIB").textContent = session;
}

function classifyText(text) {
    const t = text.toLowerCase();
    let currency = "USD";
    let category = "FISKAL_POLITIK";
    let catalyst = "Kebijakan Fiskal & Anggaran";

    if (t.includes("ecb") || t.includes("euro") || t.includes("germany") || t.includes("france") || t.includes("eur/")) {
        currency = "EUR";
    } else if (t.includes("boe") || t.includes("uk ") || t.includes("britain") || t.includes("sterling") || t.includes("gbp/")) {
        currency = "GBP";
    } else if (t.includes("boj") || t.includes("japan") || t.includes("yen") || t.includes("tokyo") || t.includes("jpy")) {
        currency = "JPY";
    } else if (t.includes("gold") || t.includes("xau") || t.includes("war") || t.includes("geopolitic") || t.includes("conflict") || t.includes("sanction") || t.includes("middle east") || t.includes("iran") || t.includes("israel") || t.includes("ukraine") || t.includes("russia")) {
        currency = "XAU";
    } else if (t.includes("rba") || t.includes("australia") || t.includes("aud/")) {
        currency = "AUD";
    } else if (t.includes("boc") || t.includes("canada") || t.includes("cad")) {
        currency = "CAD";
    }

    if (t.includes("fed") || t.includes("ecb") || t.includes("boe") || t.includes("boj") || t.includes("central bank") || t.includes("interest rate") || t.includes("inflation") || t.includes("cpi") || t.includes("powell") || t.includes("lagarde")) {
        category = "BANK_SENTRAL";
        catalyst = "Kebijakan Moneter & Bank Sentral";
    } else if (t.includes("war") || t.includes("tariff") || t.includes("sanction") || t.includes("geopolitic") || t.includes("conflict") || t.includes("military") || t.includes("middle east") || t.includes("trade")) {
        category = "GEOPOLITIK";
        catalyst = "Geopolitik, Konflik & Tarif Dagang";
    } else if (t.includes("election") || t.includes("parliament") || t.includes("minister") || t.includes("coalition") || t.includes("senate") || t.includes("congress")) {
        category = "FISKAL_POLITIK";
        catalyst = "Stabilitas Pemerintahan & Pemilu";
    }

    return { currency, category, catalyst };
}

function updateDashboardMetrics(items) {
    document.getElementById("totalNewsCount").textContent = `${items.length} Berita Aktif`;

    if (items.length === 0) return;

    const currencyCounts = {};
    let riskOffSignals = 0;
    let riskOnSignals = 0;

    items.forEach((item) => {
        currencyCounts[item.currency] = (currencyCounts[item.currency] || 0) + 1;
        const combined = `${item.title} ${item.summary_source}`.toLowerCase();
        if (bearishKeywords.some((k) => combined.includes(k))) riskOffSignals++;
        if (bullishKeywords.some((k) => combined.includes(k))) riskOnSignals++;
    });

    const topCurrency = Object.keys(currencyCounts).reduce((a, b) =>
        currencyCounts[a] > currencyCounts[b] ? a : b
    );
    document.getElementById("topActiveCurrency").textContent = `${topCurrency} (${currencyCounts[topCurrency]} Berita)`;

    const modeEl = document.getElementById("globalRiskMode");
    if (riskOffSignals > riskOnSignals + 1) {
        modeEl.textContent = "RISK-OFF (Waspada / Safe Haven Kuat)";
        modeEl.style.color = "#b91c1c";
    } else if (riskOnSignals > riskOffSignals + 1) {
        modeEl.textContent = "RISK-ON (Optimis / Mata Uang Komoditas)";
        modeEl.style.color = "#15803d";
    } else {
        modeEl.textContent = "MIXED / MENUNGGU KATALIS";
        modeEl.style.color = "#b45309";
    }
}

async function fetchFromGitHubData() {
    const response = await fetch("data/news.json?t=" + Date.now());
    if (!response.ok) throw new Error("data/news.json belum tersedia");
    const data = await response.json();
    document.getElementById("syncStatus").textContent = `GitHub Auto-Sync • ${data.updated_at || "Terbaru"}`;
    document.getElementById("feedSourceLabel").textContent = "Multi-Source GitHub Cron (Fed, ECB, Geopolitik, Forex)";
    return data.articles || [];
}

async function fetchLiveMultiRSS() {
    const feeds = [
        { name: "FXStreet Central Banks", url: "https://www.fxstreet.com/rss/news" },
        { name: "Reuters/CNBC World & Geopolitics", url: "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362" },
        { name: "Federal Reserve Official", url: "https://www.federalreserve.gov/feeds/press_all.xml" }
    ];

    const allArticles = [];
    for (const feed of feeds) {
        try {
            const apiUrl = `https://api.rss2json.com/v1/api.json?rss_url=${encodeURIComponent(feed.url)}`;
            const res = await fetch(apiUrl);
            if (!res.ok) continue;
            const json = await res.json();
            if (json.items) {
                json.items.slice(0, 6).forEach((item) => {
                    const cleanDesc = (item.description || "").replace(/<[^>]*>?/gm, "").trim();
                    const classified = classifyText(`${item.title} ${cleanDesc}`);
                    allArticles.push({
                        title: item.title,
                        summary_source: cleanDesc || item.title,
                        published: item.pubDate || "Live",
                        source: feed.name,
                        currency: classified.currency,
                        category: classified.category,
                        catalyst: classified.catalyst,
                        link: item.link || ""
                    });
                });
            }
        } catch (e) {
            // Lewati jika satu sumber sedang lambat
        }
    }

    if (allArticles.length === 0) throw new Error("Semua sumber live RSS gagal");

    const nowTime = new Date().toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit" });
    document.getElementById("syncStatus").textContent = `Live Real-Time Sync • ${nowTime} WIB`;
    document.getElementById("feedSourceLabel").textContent = "Live Multi-RSS (The Fed, FXStreet, Geopolitik Dunia)";
    return allArticles;
}

async function loadNewsData(forceLive = false) {
    const listEl = document.getElementById("newsFeedList");
    listEl.innerHTML = '<div class="loading-text">Menyinkronkan berita bank sentral dan geopolitik...</div>';

    try {
        if (forceLive) {
            loadedNewsItems = await fetchLiveMultiRSS();
        } else {
            try {
                loadedNewsItems = await fetchFromGitHubData();
                if (loadedNewsItems.length <= 2) {
                    loadedNewsItems = await fetchLiveMultiRSS();
                }
            } catch (e) {
                loadedNewsItems = await fetchLiveMultiRSS();
            }
        }
        updateDashboardMetrics(loadedNewsItems);
        renderFilteredFeed();
    } catch (err) {
        listEl.innerHTML = '<div class="loading-text">Koneksi feed terbatas. Anda tetap dapat menempelkan teks berita secara manual di bawah.</div>';
        document.getElementById("syncStatus").textContent = "Mode Manual";
    }
}

function renderFilteredFeed() {
    const listEl = document.getElementById("newsFeedList");
    const curFilter = document.getElementById("currencyFilter").value;
    const catFilter = document.getElementById("categoryFilter").value;
    listEl.innerHTML = "";

    const filtered = loadedNewsItems.filter((item) => {
        const matchCur = curFilter === "ALL" ||
            (curFilter === "AUD" ? ["AUD", "CAD", "CHF"].includes(item.currency) : item.currency === curFilter);
        const matchCat = catFilter === "ALL" || item.category === catFilter;
        return matchCur && matchCat;
    });

    if (filtered.length === 0) {
        listEl.innerHTML = '<div class="loading-text">Tidak ada berita yang cocok dengan kombinasi filter ini.</div>';
        return;
    }

    const catLabels = {
        "BANK_SENTRAL": "Bank Sentral",
        "GEOPOLITIK": "Geopolitik",
        "FISKAL_POLITIK": "Politik/Fiskal"
    };

    filtered.forEach((item) => {
        const div = document.createElement("div");
        div.className = "feed-item";
        div.innerHTML = `
            <div class="feed-item-main">
                <span class="feed-title">${item.title}</span>
                <span class="feed-meta">${item.source || "Feed"} &bull; ${item.published || ""}</span>
            </div>
            <div class="feed-badges">
                <span class="feed-tag">${item.currency}</span>
                <span class="cat-tag">${catLabels[item.category] || "Fundamental"}</span>
            </div>
        `;
        div.addEventListener("click", () => {
            document.getElementById("currencySelect").value = item.currency || "USD";
            document.getElementById("catalystSelect").value = item.catalyst || "Kebijakan Moneter & Bank Sentral";
            document.getElementById("newsInput").value = `${item.title}\n\n${item.summary_source}`;
            currentSelectedLink = item.link || "";
            document.getElementById("analyzerForm").dispatchEvent(new Event("submit"));
        });
        listEl.appendChild(div);
    });
}

function summarizeText(text) {
    const sentences = text
        .replace(/\s+/g, " ")
        .split(/(?<=[.!?])\s+/)
        .filter((s) => s.trim().length > 12);

    if (sentences.length === 0) return text.trim();
    if (sentences.length === 1) return sentences[0];
    return sentences.slice(0, 2).join(" ");
}

function analyzeSentiment(text, currency) {
    const lowerText = text.toLowerCase();
    let bullScore = 0;
    let bearScore = 0;
    const foundWords = [];

    bullishKeywords.forEach((word) => {
        if (lowerText.includes(word)) {
            bullScore++;
            foundWords.push(word);
        }
    });

    bearishKeywords.forEach((word) => {
        if (lowerText.includes(word)) {
            bearScore++;
            foundWords.push(word);
        }
    });

    let label = "Netral / Konsolidasi";
    let badgeClass = "badge-neutral";
    let riskContext = "Belum ada perubahan kebijakan ekstrem; harga cenderung menunggu katalis lanjutan.";
    let impactLevel = "MEDIUM IMPACT";

    if (bullScore + bearScore >= 2) {
        impactLevel = "HIGH IMPACT";
    }

    if (currency === "XAU") {
        if (bearScore > bullScore) {
            label = "Bullish XAU (Safe Haven Demand)";
            badgeClass = "badge-bullish";
            riskContext = "Ketegangan geopolitik/risiko pasar memicu arus modal masuk ke Emas (XAU) dan mata uang safe haven (USD/CHF).";
            impactLevel = "HIGH IMPACT";
        } else if (bullScore > bearScore) {
            label = "Bearish XAU (Risk-On / Yields Naik)";
            badgeClass = "badge-bearish";
            riskContext = "Meredanya risiko atau penguatan imbal hasil obligasi menekan daya tarik aset lindung nilai.";
        }
    } else {
        if (bullScore > bearScore) {
            label = `Bullish ${currency}`;
            badgeClass = "badge-bullish";
            riskContext = `Sinyal kebijakan ketat/stabilitas ekonomi mendukung penguatan ${currency} terhadap mata uang berimbal hasil rendah.`;
        } else if (bearScore > bullScore) {
            label = `Bearish ${currency}`;
            badgeClass = "badge-bearish";
            riskContext = `Tekanan dovish/risiko politik berpotensi memicu aksi jual pada ${currency} dan pelarian modal ke USD/CHF/XAU.`;
        }
    }

    return {
        label,
        badgeClass,
        riskContext,
        impactLevel,
        keywords: foundWords.length > 0 ? [...new Set(foundWords)].join(", ") : "Konteks umum"
    };
}

document.getElementById("analyzerForm").addEventListener("submit", function (e) {
    e.preventDefault();
    const currency = document.getElementById("currencySelect").value;
    const catalyst = document.getElementById("catalystSelect").value;
    const rawText = document.getElementById("newsInput").value;

    const coreFact = summarizeText(rawText);
    const sentiment = analyzeSentiment(rawText, currency);

    document.getElementById("outCurrencyCatalyst").textContent = `${currency} — ${catalyst}`;
    document.getElementById("outImpactLevel").textContent = sentiment.impactLevel;

    const sentimentEl = document.getElementById("outSentiment");
    sentimentEl.textContent = sentiment.label;
    sentimentEl.className = `badge ${sentiment.badgeClass}`;

    document.getElementById("outCoreFact").textContent = coreFact;
    document.getElementById("outRiskContext").textContent = sentiment.riskContext;
    document.getElementById("outPairsWatch").textContent = pairRecommendations[currency] || `${currency}/USD`;
    document.getElementById("outKeywords").textContent = sentiment.keywords;

    const linkBtn = document.getElementById("openSourceLink");
    if (currentSelectedLink && currentSelectedLink.startsWith("http")) {
        linkBtn.href = currentSelectedLink;
        linkBtn.classList.remove("hidden");
    } else {
        linkBtn.classList.add("hidden");
    }

    document.getElementById("summaryOutput").classList.remove("hidden");
});

document.getElementById("copySummaryBtn").addEventListener("click", function () {
    const currencyCatalyst = document.getElementById("outCurrencyCatalyst").textContent;
    const sentiment = document.getElementById("outSentiment").textContent;
    const fact = document.getElementById("outCoreFact").textContent;
    const context = document.getElementById("outRiskContext").textContent;
    const pairs = document.getElementById("outPairsWatch").textContent;

    const formatted = `[FUNDAMENTAL BRIEFING]\nAset & Katalis: ${currencyCatalyst}\nBias: ${sentiment}\nInti Fakta: ${fact}\nDampak: ${context}\nPair Pantauan: ${pairs}`;
    navigator.clipboard.writeText(formatted).then(() => {
        const btn = document.getElementById("copySummaryBtn");
        btn.textContent = "Laporan Tersalin!";
        setTimeout(() => {
            btn.textContent = "Salin Laporan ke Clipboard";
        }, 2000);
    });
});

function updateInterestRateCalc() {
    const base = document.getElementById("baseCurrency").value.toUpperCase() || "BASE";
    const quote = document.getElementById("quoteCurrency").value.toUpperCase() || "QUOTE";
    const baseRate = parseFloat(document.getElementById("baseRate").value) || 0;
    const quoteRate = parseFloat(document.getElementById("quoteRate").value) || 0;

    const spread = baseRate - quoteRate;
    const spreadFormatted = (spread >= 0 ? "+" : "") + spread.toFixed(2) + "%";
    document.getElementById("rateSpread").textContent = spreadFormatted;

    let biasText = `Bias Fundamental: Netral antara ${base} dan ${quote}`;
    if (spread > 0.25) {
        biasText = `Bias Fundamental: Bullish ${base} / Bearish ${quote} (Carry Trade Positif)`;
    } else if (spread < -0.25) {
        biasText = `Bias Fundamental: Bearish ${base} / Bullish ${quote} (Tekanan Jual pada ${base}/${quote})`;
    }
    document.getElementById("rateBias").textContent = biasText;
}

document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
        document.getElementById("baseCurrency").value = btn.dataset.base;
        document.getElementById("baseRate").value = btn.dataset.brate;
        document.getElementById("quoteCurrency").value = btn.dataset.quote;
        document.getElementById("quoteRate").value = btn.dataset.qrate;
        updateInterestRateCalc();
    });
});

["baseCurrency", "quoteCurrency", "baseRate", "quoteRate"].forEach((id) => {
    document.getElementById(id).addEventListener("input", updateInterestRateCalc);
});

const checkboxes = document.querySelectorAll(".risk-check");
checkboxes.forEach((cb) => {
    cb.addEventListener("change", () => {
        const checkedCount = document.querySelectorAll(".risk-check:checked").length;
        const statusEl = document.getElementById("checklistProgress");
        statusEl.textContent = `${checkedCount} / ${checkboxes.length} Terpenuhi`;
        statusEl.style.color = checkedCount === checkboxes.length ? "#166534" : "#1e293b";
    });
});

document.getElementById("currencyFilter").addEventListener("change", renderFilteredFeed);
document.getElementById("categoryFilter").addEventListener("change", renderFilteredFeed);
document.getElementById("refreshFeedBtn").addEventListener("click", () => loadNewsData(true));

// Inisialisasi real-time
updateSessionWIB();
setInterval(updateSessionWIB, 60 * 1000);
loadNewsData(false);
updateInterestRateCalc();
setInterval(() => loadNewsData(true), 3 * 60 * 1000);
