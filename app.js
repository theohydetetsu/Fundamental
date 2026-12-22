let allArticles = [];
let activeCategory = "ALL";
let activeCurrency = "ALL";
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
    const url = `https://googleapis.com{encodeURIComponent(text)}`;
    const res = await fetch(url);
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

function analyzeForexContext(title, desc, currency, category) {
  const text = `${title} ${desc}`.toLowerCase();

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
  let countryImpact = `Menjaga stabilitas likuiditas sektor keuangan & ekspektasi pasar di ${countryName}.`;
  let duration = "Jangka Pendek (1 – 4 Jam / Intraday)";
  let strategy = "Pantau reaksi penutupan candle H1/H4 sebelum masuk posisi.";

  const rateDecisionWords = ["interest rate", "rate hike", "rate cut", "monetary policy", "suku bunga", "kebijakan moneter", "powell", "lagarde", "boj", "boe", "fomc"];
  const macroDataWords = ["inflation", "cpi", "gdp", "nfp", "unemployment", "payroll", "inflasi", "pengangguran", "pertumbuhan ekonomi"];
  const bankingWords = ["macroprudential", "banking", "capital buffer", "liquidity", "makroprudensial", "perbankan", "penyangga modal", "likuiditas", "reformasi"];
  const hawkishWords = ["hike", "rate increase", "hawkish", "inflation rises", "strong jobs", "tightening", "naikkan suku bunga", "inflasi naik", "ketat"];
  const dovishWords = ["cut", "rate cut", "dovish", "slowdown", "recession", "easing", "pangkas suku bunga", "resesi", "perlambatan"];
  const riskOffWords = ["war", "conflict", "attack", "sanction", "tariff", "crisis", "military", "perang", "konflik", "sanksi", "tarif", "krisis"];

  // Tentukan Durasi & Dampak Spesifik ke Negara
  if (riskOffWords.some(w => text.includes(w))) {
    impact = "HIGH IMPACT (RISK-OFF)";
    bias = "BULLISH SAFE HAVEN (XAU, USD, JPY, CHF)";
    countryImpact = `Memicu arus keluar modal (capital outflow) dari aset berisiko dan menekan stabilitas perdagangan ${countryName}.`;
    duration = "Menengah – Panjang (2 – 7 Hari / Hingga Mereda)";
    strategy = "Prioritaskan peluang Buy pada Emas (XAU/USD) atau USD/CHF, hindari mata uang komoditas (AUD/NZD).";
  } else if (rateDecisionWords.some(w => text.includes(w))) {
    impact = "HIGH IMPACT";
    duration = "Jangka Panjang (1 – 4 Minggu / Tren H4–D1)";
    if (hawkishWords.some(w => text.includes(w))) {
      bias = `BULLISH ${currency} (HAWKISH)`;
      countryImpact = `Biaya pinjaman di ${countryName} tetap tinggi/naik untuk meredam inflasi; imbal hasil obligasi naik & menarik modal asing.`;
      strategy = `Cari peluang Buy ${currency} terhadap mata uang yang bank sentralnya lebih dovish (seperti JPY).`;
    } else if (dovishWords.some(w => text.includes(w))) {
      bias = `BEARISH ${currency} (DOVISH)`;
      countryImpact = `Pelonggaran kredit mendorong pertumbuhan bisnis di ${countryName}, namun menurunkan daya tarik imbal hasil ${currency}.`;
      strategy = `Cari peluang Sell ${currency} atau pertimbangkan Buy XAU/USD jika terkait USD.`;
    } else {
      countryImpact = `Pasar menilai ulang proyeksi arah suku bunga acuan dan biaya pendanaan domestik di ${countryName}.`;
    }
  } else if (macroDataWords.some(w => text.includes(w))) {
    impact = "HIGH IMPACT";
    duration = "Jangka Menengah (1 – 3 Hari / Swing Pendek)";
    countryImpact = `Mengubah ekspektasi pasar terhadap kesehatan daya beli, inflasi, dan langkah bank sentral ${countryName} berikutnya.`;
  } else if (bankingWords.some(w => text.includes(w))) {
    impact = "LOW – MEDIUM IMPACT";
    duration = "Jangka Menengah – Panjang (Struktural / Non-Volatil)";
    countryImpact = `Memperkuat ketahanan sistem perbankan & kredit di ${countryName}, namun jarang memicu lonjakan harga seketika.`;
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

    const releaseWIB = formatReleaseDateWIB(item.published);
    const analysis = analyzeForexContext(titleID, descID, item.currency, item.category);
    const isDuplicateDesc = descID.trim().toLowerCase() === titleID.trim().toLowerCase();

    const div = document.createElement("div");
    div.className = "feed-item";
    div.innerHTML = `
      <div class="feed-meta">
        <span class="pill-curr">${item.currency}</span>
        <span class="pill-cat">${item.catalyst}</span>
        ${analysis.impact.includes("HIGH") ? `<span class="pill-impact-high">${analysis.impact}</span>` : ""}
        <span>• ${item.source}</span>
      </div>
      <div class="feed-date">🕒 Rilis: ${releaseWIB}</div>
      <div class="feed-title">${titleID}</div>
      ${!isDuplicateDesc ? `<div class="feed-desc">${descID.slice(0, 150)}${descID.length > 150 ? "..." : ""}</div>` : ""}
      <div class="feed-intel-strip">
        <div class="intel-row">
          <span class="intel-label">Dampak ke ${analysis.countryName}</span>
          <span class="intel-val">${analysis.countryImpact}</span>
        </div>
