let allArticles = [];
let activeCategory = "ALL";
let activeCurrency = "ALL";
let liveRates = {
  USD: 4.50,
  EUR: 3.15,
  GBP: 4.75,
  JPY: 0.50,
  AUD: 4.35,
  CAD: 3.25,
  CHF: 0.50
};
const translationCache = {};

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  });
}

async function autoTranslateToID(text) {
  if (!text) return "";
  if (translationCache[text]) return translationCache[text];

  const idMarkers = ["suku bunga", "inflasi", "bank sentral", "menguat", "melemah", "kebijakan", "pasar", "memperbarui"];
  const lower = text.toLowerCase();
  if (idMarkers.some(m => lower.includes(m))) {
    return text;
  }

  try {
    const endpoint = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=id&dt=t&q=";
    const res = await fetch(endpoint + encodeURIComponent(text));
    const data = await res.json();
    const translated = data[0].map(item => item[0]).join("");
    translationCache[text] = translated;
    return translated;
  } catch (e) {
    return text;
  }
}

function formatReleaseDateWIB(pubDateStr) {
  if (!pubDateStr || pubDateStr === "Auto-Sync Ready") {
    return "Rilis Terbaru (Terjadwal)";
  }
  const parsed = new Date(pubDateStr);
  if (isNaN(parsed.getTime())) {
    return pubDateStr;
  }
  return parsed.toLocaleString("id-ID", {
    timeZone: "Asia/Jakarta",
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  }) + " WIB";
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

function analyzeForexContext(title, desc, currency) {
  const text = (title + " " + desc).toLowerCase();

  const countryMap = {
    USD: "Amerika Serikat (AS)",
    EUR: "Zona Euro (Uni Eropa)",
    GBP: "Inggris (UK)",
    JPY: "Jepang",
    XAU: "Global / Safe Haven",
    AUD: "Australia",
    CAD: "Kanada"
  };
  const countryName = countryMap[currency] || "Ekonomi Global";

  let bias = "NETRAL / KONSOLIDASI";
  let impact = "MEDIUM IMPACT";
  let countryImpact = "Menjaga stabilitas likuiditas sektor keuangan & ekspektasi pasar di " + countryName + ".";
  let duration = "Jangka Pendek (1 - 4 Jam / Intraday)";
  let strategy = "Pantau reaksi penutupan candle H1/H4 sebelum masuk posisi.";

  const rateDecisionWords = ["interest rate", "rate hike", "rate cut", "monetary policy", "suku bunga", "kebijakan moneter", "powell", "lagarde", "boj", "boe", "fomc"];
  const macroDataWords = ["inflation", "cpi", "gdp", "nfp", "unemployment", "payroll", "inflasi", "pengangguran", "pertumbuhan ekonomi"];
  const bankingWords = ["macroprudential", "banking", "capital buffer", "liquidity", "makroprudensial", "perbankan", "penyangga modal", "likuiditas", "reformasi"];
  const hawkishWords = ["hike", "rate increase", "hawkish", "inflation rises", "strong jobs", "tightening", "naikkan suku bunga", "inflasi naik", "ketat"];
  const dovishWords = ["cut", "rate cut", "dovish", "slowdown", "recession", "easing", "pangkas suku bunga", "resesi", "perlambatan"];
  const riskOffWords = ["war", "conflict", "attack", "sanction", "tariff", "crisis", "military", "perang", "konflik", "sanksi", "tarif", "krisis"];

  if (riskOffWords.some(w => text.includes(w))) {
    impact = "HIGH IMPACT (RISK-OFF)";
    bias = "BULLISH SAFE HAVEN (XAU, USD, JPY, CHF)";
    countryImpact = "Memicu arus keluar modal (capital outflow) dari aset berisiko dan menekan stabilitas perdagangan " + countryName + ".";
    duration = "Menengah - Panjang (2 - 7 Hari / Hingga Mereda)";
    strategy = "Prioritaskan peluang Buy pada Emas (XAU/USD) atau USD/CHF, hindari mata uang komoditas (AUD/NZD).";
  } else if (rateDecisionWords.some(w => text.includes(w))) {
    impact = "HIGH IMPACT";
    duration = "Jangka Panjang (1 - 4 Minggu / Tren H4-D1)";
    if (hawkishWords.some(w => text.includes(w))) {
      bias = "BULLISH " + currency + " (HAWKISH)";
      countryImpact = "Biaya pinjaman di " + countryName + " tetap tinggi/naik untuk meredam inflasi; imbal hasil obligasi naik & menarik modal asing.";
      strategy = "Cari peluang Buy " + currency + " terhadap mata uang yang bank sentralnya lebih dovish (seperti JPY).";
    } else if (dovishWords.some(w => text.includes(w))) {
      bias = "BEARISH " + currency + " (DOVISH)";
      countryImpact = "Pelonggaran kredit mendorong pertumbuhan bisnis di " + countryName + ", namun menurunkan daya tarik imbal hasil " + currency + ".";
      strategy = "Cari peluang Sell " + currency + " atau pertimbangkan Buy XAU/USD jika terkait USD.";
    } else {
      countryImpact = "Pasar menilai ulang proyeksi arah suku bunga acuan dan biaya pendanaan domestik di " + countryName + ".";
    }
  } else if (macroDataWords.some(w => text.includes(w))) {
    impact = "HIGH IMPACT";
    duration = "Jangka Menengah (1 - 3 Hari / Swing Pendek)";
    countryImpact = "Mengubah ekspektasi pasar terhadap kesehatan daya beli, inflasi, dan langkah bank sentral " + countryName + " berikutnya.";
  } else if (bankingWords.some(w => text.includes(w))) {
    impact = "LOW - MEDIUM IMPACT";
    duration = "Jangka Menengah - Panjang (Struktural / Non-Volatil)";
    countryImpact = "Memperkuat ketahanan sistem perbankan & kredit di " + countryName + ", namun jarang memicu lonjakan harga seketika.";
    strategy = "Gunakan sebagai konfirmasi fundamental latar belakang; tidak cocok untuk scalping berita instan.";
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
    countryName,
    countryImpact,
    duration,
    strategy,
    pairs: pairMap[currency] || "USD/JPY, EUR/USD, XAU/USD"
  };
}

function updateDashboardStats(articles) {
  document.getElementById("news-count").textContent = articles.length + " Berita Aktif";

  const currCounts = {};
  let riskOffScore = 0;
  let riskOnScore = 0;

  articles.forEach(a => {
    currCounts[a.currency] = (currCounts[a.currency] || 0) + 1;
    const t = (a.title + " " + a.summary_source).toLowerCase();
    if (["war", "conflict", "tariff", "sanction", "crisis", "perang", "konflik", "tarif"].some(w => t.includes(w))) riskOffScore++;
    if (["growth", "recovery", "cut", "stimulus", "pertumbuhan", "pemulihan"].some(w => t.includes(w))) riskOnScore++;
  });

  const sortedCurr = Object.entries(currCounts).sort((a, b) => b[1] - a[1]);
  if (sortedCurr.length > 0) {
    document.getElementById("top-currency").textContent = sortedCurr[0][0] + " (" + sortedCurr[0][1] + " Berita)";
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

function makeEl(tag, className, textContent) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (textContent) el.textContent = textContent;
  return el;
}

async function renderFeed() {
  const feedEl = document.getElementById("feed-list");
  const filtered = allArticles.filter(item => {
    const matchCat = activeCategory === "ALL" || item.category === activeCategory;
    const matchCurr = activeCurrency === "ALL" || item.currency === activeCurrency;
    return matchCat && matchCurr;
  });

  if (filtered.length === 0) {
    feedEl.textContent = "";
    feedEl.appendChild(makeEl("div", "loading-box", "Tidak ada berita untuk kombinasi filter ini."));
    return;
  }

  feedEl.textContent = "";
  for (const item of filtered) {
    const titleID = item.title_id || await autoTranslateToID(item.title);
    const descID = item.summary_id || await autoTranslateToID(item.summary_source);
    item.title_id = titleID;
    item.summary_id = descID;

    const releaseWIB = formatReleaseDateWIB(item.published);
    const analysis = analyzeForexContext(titleID, descID, item.currency);
    const isDuplicateDesc = descID.trim().toLowerCase() === titleID.trim().toLowerCase();

    const card = makeEl("div", "feed-item");

    const meta = makeEl("div", "feed-meta");
    meta.appendChild(makeEl("span", "pill-curr", item.currency));
    meta.appendChild(makeEl("span", "pill-cat", item.catalyst));
    if (analysis.impact.includes("HIGH")) {
      meta.appendChild(makeEl("span", "pill-impact-high", analysis.impact));
    }
    meta.appendChild(makeEl("span", "", "• " + item.source));
    card.appendChild(meta);

    card.appendChild(makeEl("div", "feed-date", "Rilis: " + releaseWIB));
    card.appendChild(makeEl("div", "feed-title", titleID));

    if (!isDuplicateDesc && descID) {
      const shortDesc = descID.length > 150 ? descID.slice(0, 150) + "..." : descID;
      card.appendChild(makeEl("div", "feed-desc", shortDesc));
    }

    const intelStrip = makeEl("div", "feed-intel-strip");

    const rowCountry = makeEl("div", "intel-row");
    rowCountry.appendChild(makeEl("span", "intel-label", "Dampak ke " + analysis.countryName));
    rowCountry.appendChild(makeEl("span", "intel-val", analysis.countryImpact));
    intelStrip.appendChild(rowCountry);

    const rowDur = makeEl("div", "intel-row");
    rowDur.appendChild(makeEl("span", "intel-label", "Estimasi Durasi Pengaruh ke " + item.currency));
    rowDur.appendChild(makeEl("span", "intel-duration", analysis.duration));
    intelStrip.appendChild(rowDur);

    card.appendChild(intelStrip);
    card.addEventListener("click", () => showSummary(item, titleID, descID, analysis, releaseWIB));
    feedEl.appendChild(card);
  }
}

function showSummary(item, titleID, descID, analysis, releaseWIB) {
  const box = document.getElementById("summary-output");
  box.classList.remove("hidden");
  document.getElementById("sum-impact").textContent = analysis.impact;
  document.getElementById("sum-source").textContent = item.source + " • Rilis: " + (releaseWIB || formatReleaseDateWIB(item.published));
  document.getElementById("sum-title").textContent = titleID;
  document.getElementById("sum-currency").textContent = item.currency + " (" + analysis.countryName + ")";
  document.getElementById("sum-pairs").textContent = analysis.pairs;
  document.getElementById("sum-catalyst").textContent = item.catalyst + " | " + analysis.duration;
  document.getElementById("sum-bias").textContent = analysis.bias;
  document.getElementById("sum-core").textContent = descID + " — Dampak Domestik: " + analysis.countryImpact;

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

function renderRatesBoard() {
  const board = document.getElementById("rates-board");
  if (!board) return;
  board.textContent = "";
  Object.entries(liveRates).forEach(([curr, val]) => {
    board.appendChild(makeEl("span", "rate-chip", curr + ": " + Number(val).toFixed(2) + "%"));
  });
}

async function loadLiveRates() {
  try {
    const res = await fetch("data/rates.json?t=" + Date.now());
    if (!res.ok) return;
    const data = await res.json();
    if (data && data.rates) {
      liveRates = { ...liveRates, ...data.rates };
      const tag = document.getElementById("rates-updated");
      if (tag && data.updated_at) {
        tag.textContent = "Live Sync • " + data.updated_at;
      }
      renderRatesBoard();
      applyPairPreset("USD", "JPY");
    }
  } catch (e) {
    renderRatesBoard();
  }
}

function applyPairPreset(base, quote) {
  document.getElementById("base-curr").value = base;
  document.getElementById("quote-curr").value = quote;
  document.getElementById("base-rate").value = (liveRates[base] !== undefined ? liveRates[base] : 4.00).toFixed(2);
  document.getElementById("quote-rate").value = (liveRates[quote] !== undefined ? liveRates[quote] : 1.00).toFixed(2);
  calculateRateDiff();
}

async function loadNewsData() {
  try {
    const res = await fetch("data/news.json?t=" + Date.now());
    const data = await res.json();
    allArticles = data.articles || [];
    document.getElementById("live-status").textContent = "Auto-Sync • " + (data.updated_at || "Aktif");
    updateDashboardStats(allArticles);
    await renderFeed();
  } catch (err) {
    const feedEl = document.getElementById("feed-list");
    feedEl.textContent = "";
    feedEl.appendChild(makeEl("div", "loading-box", "Gagal memuat data/news.json. Pastikan repository sudah ter-update."));
  }
}

function calculateRateDiff() {
  const base = document.getElementById("base-curr").value.toUpperCase() || "BASE";
  const quote = document.getElementById("quote-curr").value.toUpperCase() || "QUOTE";
  const rb = parseFloat(document.getElementById("base-rate").value) || 0;
  const rq = parseFloat(document.getElementById("quote-rate").value) || 0;
  const diff = (rb - rq).toFixed(2);
  const resBox = document.getElementById("rate-result");

  resBox.textContent = "";
  if (diff > 0) {
    resBox.appendChild(makeEl("strong", "", "Selisih Spread: +" + diff + "%"));
    resBox.appendChild(makeEl("p", "", "Bias Fundamental: Bullish " + base + " / Bearish " + quote + " (Carry Trade Positif)"));
  } else if (diff < 0) {
    resBox.appendChild(makeEl("strong", "", "Selisih Spread: " + diff + "%"));
    resBox.appendChild(makeEl("p", "", "Bias Fundamental: Bearish " + base + " / Bullish " + quote + " (Carry Trade Negatif)"));
  } else {
    resBox.appendChild(makeEl("strong", "", "Selisih Spread: 0.00%"));
    resBox.appendChild(makeEl("p", "", "Bias Fundamental: Netral (Suku Bunga Seimbang)"));
  }
}

document.addEventListener("DOMContentLoaded", () => {
  updateMarketSession();
  renderRatesBoard();
  loadLiveRates();
  loadNewsData();
  setInterval(() => {
    loadNewsData();
    loadLiveRates();
  }, 180000);

  document.getElementById("btn-sync-now").addEventListener("click", () => {
    document.getElementById("live-status").textContent = "Menyinkronkan...";
    loadNewsData();
    loadLiveRates();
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
    const analysis = analyzeForexContext(translated, translated, "USD");
    const nowIso = new Date().toISOString();
    showSummary(
      { source: "Analisis Manual Trader", published: nowIso, currency: "USD", catalyst: "Katalis Kustom", title: raw },
      translated.slice(0, 90) + (translated.length > 90 ? "..." : ""),
      translated,
      analysis,
      formatReleaseDateWIB(nowIso)
    );
  });

  document.getElementById("btn-clear-custom").addEventListener("click", () => {
    document.getElementById("custom-news-input").value = "";
  });

  document.getElementById("btn-copy-summary").addEventListener("click", () => {
    const title = document.getElementById("sum-title").textContent;
    const bias = document.getElementById("sum-bias").textContent;
    const pairs = document.getElementById("sum-pairs").textContent;
    const catalyst = document.getElementById("sum-catalyst").textContent;
    const core = document.getElementById("sum-core").textContent;
    const text = "[FOREX FUNDAMENTAL SUMMARY]
Judul: " + title + "
Pair: " + pairs + "
Katalis & Durasi: " + catalyst + "
Bias: " + bias + "
Inti: " + core;
    navigator.clipboard.writeText(text);
    alert("Ringkasan fundamental berhasil disalin!");
  });

  document.querySelectorAll(".preset-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      applyPairPreset(btn.dataset.base, btn.dataset.quote);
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
      statusEl.textContent = "Kesiapan Eksekusi: " + checkedCount + " / 4 Terpenuhi (DILARANG ENTRY)";
      statusEl.className = "status-warn";
    }
  };
  checks.forEach(c => c.addEventListener("change", updateChecklist));
  document.getElementById("btn-reset-check").addEventListener("click", () => {
    checks.forEach(c => c.checked = false);
    updateChecklist();
  });
});
