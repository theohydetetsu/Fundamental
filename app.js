let allArticles = [];
let activeCategory = "ALL";
let activeCurrency = "ALL";
const translationCache = {};

// Daftarkan Service Worker agar aplikasi bisa diinstal penuh (PWA) di HP
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  });
}

// Terjemahan otomatis via Google Translate endpoint publik jika teks masih berbahasa Inggris
async function autoTranslateToID(text) {
  if (!text) return "";
  if (translationCache[text]) return translationCache[text];

  // Cek jika sudah dominan Bahasa Indonesia
  const idMarkers = ["suku bunga", "inflasi", "bank sentral", "menguat", "melemah", "kebijakan", "pasar"];
  const lower = text.toLowerCase();
  if (idMarkers.some(m => lower.includes(m))) {
    return text;
  }

  try {
    const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=id&dt=t&q=${encodeURIComponent(text)}`;
    const res = await fetch(url);
    const data = await res.json();
    const translated = data[0].map(item => item[0]).join("");
    translationCache[text] = translated;
    return translated;
  } catch (e) {
    return text;
  }
}

function updateMarketSession() {
  const now = new Date();
  const utcHour = now.getUTCHours();
  const wibHour = (utcHour + 7) % 24;
  const sessionEl = document.getElementById("market-session");
  const focusEl = document.getElementById("session-focus");

  if (wibHour >= 6 && wibHour < 14) {
    sessionEl.textContent = "Sesi Tokyo / Asia";
    focusEl.textContent = "Fokus Pair: JPY, AUD, NZD";
  } else if (wibHour >= 14 && wibHour < 19) {
    sessionEl.textContent = "Sesi London / Eropa";
    focusEl.textContent = "Fokus Pair: EUR, GBP, CHF, XAU";
  } else if (wibHour >= 19 && wibHour < 23) {
    sessionEl.textContent = "Overlap London - New York";
    focusEl.textContent = "Volatilitas Puncak: USD, EUR, GBP, XAU";
  } else {
    sessionEl.textContent = "Sesi New York / Amerika";
    focusEl.textContent = "Fokus Pair: USD, CAD, XAU";
  }
}

function analyzeForexContext(title, desc, currency, category) {
  const text = `${title} ${desc}`.toLowerCase();
  let bias = "NETRAL / MENUNGGU KONFIRMASI";
  let impact = "MEDIUM IMPACT";
  let strategy = "Pantau reaksi penutupan candle H1/H4 sebelum masuk posisi.";

  const hawkishWords = ["hike", "rate increase", "hawkish", "inflation rises", "strong jobs", "tightening", "naikkan suku bunga", "inflasi naik", "ketat"];
  const dovishWords = ["cut", "rate cut", "dovish", "slowdown", "recession", "easing", "pangkas suku bunga", "resesi", "perlambatan"];
  const riskOffWords = ["war", "conflict", "attack", "sanction", "tariff", "crisis", "military", "perang", "konflik", "sanksi", "tarif", "krisis"];

  if (riskOffWords.some(w => text.includes(w))) {
    impact = "HIGH IMPACT (RISK-OFF)";
    bias = "BULLISH SAFE HAVEN (XAU, USD, JPY, CHF)";
    strategy = "Sentimen Risk-Off mendominasi: Prioritaskan peluang Buy pada Emas (XAU/USD) atau USD/CHF, hindari aset berisiko (AUD/NZD).";
  } else if (hawkishWords.some(w => text.includes(w))) {
    impact = "HIGH IMPACT";
    bias = `BULLISH ${currency} (HAWKISH)`;
    strategy = `Potensi penguatan ${currency}: Cari peluang Buy ${currency} terhadap mata uang yang bank sentralnya lebih dovish (seperti JPY).`;
  } else if (dovishWords.some(w => text.includes(w))) {
    impact = "HIGH IMPACT";
    bias = `BEARISH ${currency} (DOVISH)`;
    strategy = `Potensi pelemahan ${currency}: Cari peluang Sell ${currency} atau pertimbangkan posisi Buy XAU/USD jika terkait USD.`;
  }

  const pairMap = {
    USD: "EUR/USD, USD/JPY, XAU/USD",
    EUR: "EUR/USD, EUR/JPY, EUR/GBP",
    GBP: "GBP/USD, GBP/JPY, EUR/GBP",
    JPY: "USD/JPY, EUR/JPY, GBP/JPY",
    XAU: "XAU/USD (Gold Spot)",
    AUD: "AUD/USD, AUD/JPY",
    CAD: "USD/CAD, CAD/JPY"
  };

  return {
    impact,
    bias,
    strategy,
    pairs: pairMap[currency] || "USD/JPY, EUR/USD, XAU/USD"
  };
}

function updateDashboardStats(articles) {
  document.getElementById("news-count").textContent = `${articles.length} Berita Aktif`;

  const currCounts = {};
  let riskOffScore = 0;
  let riskOnScore = 0;

  articles.forEach(a => {
    currCounts[a.currency] = (currCounts[a.currency] || 0) + 1;
    const t = `${a.title} ${a.summary_source}`.toLowerCase();
    if (["war", "conflict", "tariff", "sanction", "crisis", "perang", "konflik", "tarif"].some(w => t.includes(w))) riskOffScore++;
    if (["growth", "recovery", "cut", "stimulus", "pertumbuhan", "pemulihan"].some(w => t.includes(w))) riskOnScore++;
  });

  const sortedCurr = Object.entries(currCounts).sort((a, b) => b[1] - a[1]);
  if (sortedCurr.length > 0) {
    document.getElementById("top-currency").textContent = `${sortedCurr[0][0]} (${sortedCurr[0][1]} Berita)`;
  }

  const sentEl = document.getElementById("global-sentiment");
  const hintEl = document.getElementById("sentiment-hint");
  if (riskOffScore > riskOnScore) {
    sentEl.textContent = "RISK-OFF (WASPADA)";
    sentEl.style.color = "#b91c1c";
    hintEl.textContent = "Dominasi isu geopolitik/ketidakpastian -> Fokus XAU, USD, JPY";
  } else if (riskOnScore > riskOffScore) {
    sentEl.textContent = "RISK-ON (OPTIMIS)";
    sentEl.style.color = "#15803d";
    hintEl.textContent = "Prospek pertumbuhan positif -> Fokus AUD, EUR, GBP";
  } else {
    sentEl.textContent = "MIXED / MENUNGGU KATALIS";
    sentEl.style.color = "#b45309";
    hintEl.textContent = "Pasar seimbang -> Fokus rilis data bank sentral spesifik";
  }
}

async function renderFeed() {
  const feedEl = document.getElementById("feed-list");
  const filtered = allArticles.filter(item => {
    const matchCat = activeCategory === "ALL" || item.category === activeCategory;
    const matchCurr = activeCurrency === "ALL" || item.currency === activeCurrency;
    return matchCat && matchCurr;
  });

  if (filtered.length === 0) {
    feedEl.innerHTML = `<div class="loading-box">Tidak ada berita untuk kombinasi filter ini.</div>`;
    return;
  }

  feedEl.innerHTML = "";
  for (const item of filtered) {
    const titleID = item.title_id || await autoTranslateToID(item.title);
    const descID = item.summary_id || await autoTranslateToID(item.summary_source);
    item.title_id = titleID;
    item.summary_id = descID;

    const analysis = analyzeForexContext(titleID, descID, item.currency, item.category);
    const div = document.createElement("div");
    div.className = "feed-item";
    div.innerHTML = `
      <div class="feed-meta">
        <span class="pill-curr">${item.currency}</span>
        <span class="pill-cat">${item.catalyst}</span>
        ${analysis.impact.includes("HIGH") ? `<span class="pill-impact-high">${analysis.impact}</span>` : ""}
        <span>• ${item.source}</span>
      </div>
      <div class="feed-title">${titleID}</div>
      <div class="feed-desc">${descID.slice(0, 160)}${descID.length > 160 ? "..." : ""}</div>
    `;
    div.addEventListener("click", () => showSummary(item, titleID, descID, analysis));
    feedEl.appendChild(div);
  }
}

function showSummary(item, titleID, descID, analysis) {
  const box = document.getElementById("summary-output");
  box.classList.remove("hidden");
  document.getElementById("sum-impact").textContent = analysis.impact;
  document.getElementById("sum-source").textContent = `${item.source} • ${item.published || "Terbaru"}`;
  document.getElementById("sum-title").textContent = titleID;
  document.getElementById("sum-currency").textContent = item.currency;
  document.getElementById("sum-pairs").textContent = analysis.pairs;
  document.getElementById("sum-catalyst").textContent = item.catalyst;
  document.getElementById("sum-bias").textContent = analysis.bias;
  document.getElementById("sum-core").textContent = descID;

  const origWrap = document.getElementById("sum-original-wrap");
  if (item.title && item.title !== titleID) {
    origWrap.classList.remove("hidden");
    document.getElementById("sum-original").textContent = item.title;
  } else {
    origWrap.classList.add("hidden");
  }

  document.getElementById("sum-strategy").textContent = analysis.strategy;
  const linkBtn = document.getElementById("btn-read-source");
  if (item.link) {
    linkBtn.href = item.link;
    linkBtn.classList.remove("hidden");
  } else {
    linkBtn.classList.add("hidden");
  }

  box.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function loadNewsData() {
  try {
    const res = await fetch(`data/news.json?t=${Date.now()}`);
    const data = await res.json();
    allArticles = data.articles || [];
    document.getElementById("live-status").textContent = `Auto-Sync • ${data.updated_at || "Aktif"}`;
    updateDashboardStats(allArticles);
    await renderFeed();
  } catch (err) {
    document.getElementById("feed-list").innerHTML = `<div class="loading-box">Gagal memuat data/news.json. Pastikan repository sudah ter-update.</div>`;
  }
}

function calculateRateDiff() {
  const base = document.getElementById("base-curr").value.toUpperCase() || "BASE";
  const quote = document.getElementById("quote-curr").value.toUpperCase() || "QUOTE";
  const rb = parseFloat(document.getElementById("base-rate").value) || 0;
  const rq = parseFloat(document.getElementById("quote-rate").value) || 0;
  const diff = (rb - rq).toFixed(2);
  const resBox = document.getElementById("rate-result");

  if (diff > 0) {
    resBox.innerHTML = `<strong>Selisih Spread: +${diff}%</strong><p>Bias Fundamental: Bullish ${base} / Bearish ${quote} (Carry Trade Positif)</p>`;
  } else if (diff < 0) {
    resBox.innerHTML = `<strong>Selisih Spread: ${diff}%</strong><p>Bias Fundamental: Bearish ${base} / Bullish ${quote} (Carry Trade Negatif)</p>`;
  } else {
    resBox.innerHTML = `<strong>Selisih Spread: 0.00%</strong><p>Bias Fundamental: Netral (Suku Bunga Seimbang)</p>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  updateMarketSession();
  loadNewsData();
  setInterval(loadNewsData, 180000);

  document.getElementById("btn-sync-now").addEventListener("click", () => {
    document.getElementById("live-status").textContent = "Menyinkronkan...";
    loadNewsData();
  });

  document.getElementById("btn-toggle-sop").addEventListener("click", (e) => {
    const body = document.getElementById("sop-content");
    body.classList.toggle("hidden");
    e.target.textContent = body.classList.contains("hidden") ? "Tampilkan Panduan & SOP" : "Sembunyikan Panduan";
  });

  document.querySelectorAll("#category-filters .chip").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#category-filters .chip").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      activeCategory = btn.dataset.cat;
      renderFeed();
    });
  });

  document.querySelectorAll("#currency-filters .chip").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#currency-filters .chip").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      activeCurrency = btn.dataset.curr;
      renderFeed();
    });
  });

  document.getElementById("btn-analyze-custom").addEventListener("click", async () => {
    const raw = document.getElementById("custom-news-input").value.trim();
    if (!raw) return;
    const translated = await autoTranslateToID(raw);
    const analysis = analyzeForexContext(translated, translated, "USD", "CUSTOM");
    showSummary(
      { source: "Analisis Manual Trader", published: "Baru Saja", currency: "USD/GLOBAL", catalyst: "Katalis Kustom", title: raw },
      translated.slice(0, 90) + (translated.length > 90 ? "..." : ""),
      translated,
      analysis
    );
  });

  document.getElementById("btn-clear-custom").addEventListener("click", () => {
    document.getElementById("custom-news-input").value = "";
  });

  document.getElementById("btn-copy-summary").addEventListener("click", () => {
    const title = document.getElementById("sum-title").textContent;
    const bias = document.getElementById("sum-bias").textContent;
    const pairs = document.getElementById("sum-pairs").textContent;
    const core = document.getElementById("sum-core").textContent;
    const text = `[FOREX FUNDAMENTAL SUMMARY]
Judul: ${title}
Pair: ${pairs}
Bias: ${bias}
Inti: ${core}`;
    navigator.clipboard.writeText(text);
    alert("Ringkasan fundamental berhasil disalin!");
  });

  document.querySelectorAll(".preset-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.getElementById("base-curr").value = btn.dataset.base;
      document.getElementById("quote-curr").value = btn.dataset.quote;
      document.getElementById("base-rate").value = btn.dataset.rb;
      document.getElementById("quote-rate").value = btn.dataset.rq;
      calculateRateDiff();
    });
  });

  ["base-curr", "quote-curr", "base-rate", "quote-rate"].forEach(id => {
    document.getElementById(id).addEventListener("input", calculateRateDiff);
  });

  const checks = document.querySelectorAll(".risk-check");
  const statusEl = document.getElementById("checklist-status");
  const updateChecklist = () => {
    const checkedCount = Array.from(checks).filter(c => c.checked).length;
    if (checkedCount === 4) {
      statusEl.textContent = "Kesiapan Eksekusi: 4 / 4 Terpenuhi (SIAP ENTRY SESUAI RULE)";
      statusEl.className = "status-ready";
    } else {
      statusEl.textContent = `Kesiapan Eksekusi: ${checkedCount} / 4 Terpenuhi (DILARANG ENTRY)`;
      statusEl.className = "status-warn";
    }
  };
  checks.forEach(c => c.addEventListener("change", updateChecklist));
  document.getElementById("btn-reset-check").addEventListener("click", () => {
    checks.forEach(c => c.checked = false);
    updateChecklist();
  });
});
