const comparisonCopy = {
  en: {
    back: "← Change harvest details",
    backBottom: "← Change crop or location",
    eyebrow: "Your market comparison",
    title: "Nearby mandis, ranked for your harvest.",
    loading: "Calculating your estimated returns…",
    markets: "Your markets",
    ranked: "Five nearby mandis, ranked by net return",
    refresh: "Refresh prices",
    refreshing: "Refreshing…",
    refreshed: "Prices refreshed.",
    limitation: "Estimates use modal prices and your transport-cost assumption. Mandi fees, quality grades and actual route costs can change the amount you receive.",
    footer: "Made for farmers, with open price data.",
    best: "Best estimated return for",
    first: "BEST MATCH",
    modal: "Modal price / qtl",
    trend: "Recent trend",
    net: "NET RETURN",
    transport: "transport estimate",
    asof: "Price date",
    rising: "Rising",
    falling: "Falling",
    steady: "Fairly steady",
    insufficient: "Not enough history",
    km: "km est.",
    sourceDemo: "SAMPLE PRICES",
    sourceOfficial: "AGMARKNET",
    hint: "The trend is only a recent guide, not a price promise.",
    error: "Could not load the comparison. Go back and check your details."
  },
  te: {
    back: "← పంట వివరాలు మార్చండి",
    backBottom: "← పంట లేదా ప్రాంతాన్ని మార్చండి",
    eyebrow: "మీ మార్కెట్ పోలిక",
    title: "మీ పంటకు దగ్గరలోని మార్కెట్లు.",
    loading: "మీ అంచనా ఆదాయాన్ని లెక్కిస్తున్నాం…",
    markets: "మీ మార్కెట్లు",
    ranked: "నికర ఆదాయం ఆధారంగా సమీపంలోని ఐదు మార్కెట్లు",
    refresh: "ధరలను నవీకరించు",
    refreshing: "నవీకరిస్తోంది…",
    refreshed: "ధరలు నవీకరించబడ్డాయి.",
    limitation: "ఇవి మోడల్ ధర, రవాణా అంచనాలపై ఆధారపడినవి. మార్కెట్ ఫీజులు, నాణ్యత, నిజమైన రవాణా ఖర్చు మారవచ్చు.",
    footer: "రైతుల కోసం, బహిరంగ ధరల సమాచారంతో.",
    best: "అత్యుత్తమ అంచనా ఆదాయం",
    first: "మంచి ఎంపిక",
    modal: "మోడల్ ధర / క్వింటాల్",
    trend: "ఇటీవలి ధోరణి",
    net: "నికర ఆదాయం",
    transport: "రవాణా అంచనా",
    asof: "ధర తేదీ",
    rising: "పెరుగుతోంది",
    falling: "తగ్గుతోంది",
    steady: "స్థిరంగా ఉంది",
    insufficient: "సరిపడా చరిత్ర లేదు",
    km: "కి.మీ. అంచనా",
    sourceDemo: "నమూనా ధరలు",
    sourceOfficial: "AGMARKNET",
    hint: "ధరల ధోరణి ఇటీవలి సూచన మాత్రమే; ధరకు హామీ కాదు.",
    error: "పోలికను లోడ్ చేయలేకపోయాం. వెనక్కి వెళ్లి వివరాలను చూడండి."
  },
  hi: {
    back: "← फसल का विवरण बदलें",
    backBottom: "← फसल या स्थान बदलें",
    eyebrow: "आपकी मंडी तुलना",
    title: "आपकी फसल के लिए नज़दीकी मंडियाँ।",
    loading: "आपकी अनुमानित कमाई की गणना हो रही है…",
    markets: "आपकी मंडियाँ",
    ranked: "शुद्ध कमाई के अनुसार पाँच नज़दीकी मंडियाँ",
    refresh: "कीमतें ताज़ा करें",
    refreshing: "ताज़ा हो रहा है…",
    refreshed: "कीमतें ताज़ा हो गईं।",
    limitation: "अनुमान मॉडल कीमत और आपके परिवहन खर्च पर आधारित है। मंडी शुल्क, गुणवत्ता और वास्तविक रास्ते का खर्च बदल सकता है।",
    footer: "किसानों के लिए, खुले मूल्य डेटा के साथ।",
    best: "सबसे बेहतर अनुमानित कमाई",
    first: "सबसे अच्छा विकल्प",
    modal: "मॉडल कीमत / क्विंटल",
    trend: "हाल का रुझान",
    net: "शुद्ध कमाई",
    transport: "परिवहन अनुमान",
    asof: "कीमत की तारीख",
    rising: "बढ़ रही है",
    falling: "गिर रही है",
    steady: "लगभग स्थिर",
    insufficient: "इतिहास उपलब्ध नहीं",
    km: "कि.मी. अनुमान",
    sourceDemo: "नमूना कीमतें",
    sourceOfficial: "AGMARKNET",
    hint: "रुझान हाल का संकेत है, कीमत की गारंटी नहीं।",
    error: "तुलना लोड नहीं हुई। वापस जाकर विवरण देखें।"
  }
};

Object.entries(window.MandiLanguagePacks || {}).forEach(([code, pack]) => {
  if (pack.comparison) comparisonCopy[code] = { ...comparisonCopy.en, ...pack.comparison };
});

const comparisonParams = new URLSearchParams(window.location.search);
const requestedLanguage = comparisonParams.get("language") || "en";
let comparisonLanguage = comparisonCopy[requestedLanguage] ? requestedLanguage : "en";
let comparisonData = null;
const comparison$ = (id) => document.getElementById(id);

function comparisonText(key) {
  return comparisonCopy[comparisonLanguage][key] || comparisonCopy.en[key] || key;
}

function escapeComparison(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[character]));
}

function comparisonMoney(value) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0
  }).format(value || 0);
}

function setComparisonLanguage(language) {
  comparisonLanguage = comparisonCopy[language] ? language : "en";
  const locale = window.MandiLanguageCatalog?.[comparisonLanguage];
  document.documentElement.lang = locale?.tag || comparisonLanguage;
  document.documentElement.dir = locale?.dir || "ltr";
  document.querySelectorAll("[data-copy]").forEach((element) => {
    element.textContent = comparisonText(element.dataset.copy);
  });
  const select = comparison$("comparison-language");
  if (select) select.value = comparisonLanguage;
  updateBackLinks();
  if (comparisonData) renderComparison(comparisonData);
}

function populateComparisonLanguages() {
  const select = comparison$("comparison-language");
  const selected = comparisonLanguage;
  select.replaceChildren();
  Object.entries(window.MandiLanguageCatalog || {}).forEach(([code, locale]) => {
    select.add(new Option(locale.name, code));
  });
  select.value = selected;
}

function updateBackLinks() {
  const backParams = new URLSearchParams();
  ["crop", "quantity", "location", "state_code", "district_code", "village", "transport_rate", "latitude", "longitude"].forEach((key) => {
    if (comparisonParams.has(key)) backParams.set(key, comparisonParams.get(key));
  });
  backParams.set("language", comparisonLanguage);
  const backUrl = `/market?${backParams.toString()}`;
  document.querySelectorAll(".change-details").forEach((link) => { link.href = backUrl; });
}

function renderComparison(data) {
  comparisonData = data;
  comparison$("comparison-loading").hidden = true;
  comparison$("comparison-error").hidden = true;
  comparison$("comparison-results").hidden = false;
  comparison$("comparison-context").textContent = `${data.crop} · ${data.quantity} quintals · ${data.location || ""}`;
  const source = comparison$("comparison-source");
  source.textContent = data.source === "demo" ? comparisonText("sourceDemo") : comparisonText("sourceOfficial");
  source.classList.toggle("flat", data.source === "demo");
  source.classList.toggle("up", data.source !== "demo");
  source.hidden = false;

  const best = data.recommendations[0];
  comparison$("comparison-summary").innerHTML = `
    <div class="signal-icon">${data.signal.code === "rising" ? "↗" : data.signal.code === "falling" ? "↘" : "₹"}</div>
    <div class="summary-copy">
      <p class="summary-label">${comparisonText("best")}</p>
      <h3>${comparisonText("best")} · ${escapeComparison(best.mandi)}</h3>
      <p>${escapeComparison(data.signal.text)} ${comparisonText("hint")}</p>
    </div>`;

  comparison$("comparison-market-list").innerHTML = data.recommendations.map((item, index) => {
    const direction = item.trend.direction;
    const trendKey = direction === "rising" ? "rising" : direction === "falling" ? "falling" : direction === "steady" ? "steady" : "insufficient";
    const trendArrow = direction === "rising" ? "↗" : direction === "falling" ? "↘" : direction === "steady" ? "→" : "·";
    const change = item.trend.change_pct == null ? "" : ` ${Math.abs(item.trend.change_pct).toFixed(1)}%`;
    return `
      <article class="market-card ${index === 0 ? "best" : ""}">
        <div class="market-name">
          <span class="market-rank">${index === 0 ? "★" : String(index + 1).padStart(2, "0")}</span>
          <div><h3>${escapeComparison(item.mandi)}${index === 0 ? ` <span class="trend-pill up">${comparisonText("first")}</span>` : ""}</h3>
            <p>${escapeComparison(item.district)}, ${escapeComparison(item.state)} · ${item.distance_km} ${comparisonText("km")}</p></div>
        </div>
        <div class="market-metric price"><span>${comparisonText("modal")}</span><strong>${comparisonMoney(item.modal_price)}</strong></div>
        <div class="market-metric trend-metric"><span>${comparisonText("trend")}</span><span class="trend-pill ${escapeComparison(direction)}">${trendArrow} ${comparisonText(trendKey)}${change}</span></div>
        <div class="net-metric"><span class="summary-label">${comparisonText("net")}</span><strong>${comparisonMoney(item.net_total)}</strong>
          <small>${comparisonMoney(item.transport_cost)} ${comparisonText("transport")} · ${comparisonText("asof")} ${escapeComparison(item.price_date)}</small></div>
      </article>`;
  }).join("");
}

function comparisonApiParams() {
  const apiParams = new URLSearchParams();
  ["crop", "quantity", "location", "state_code", "district_code", "village", "transport_rate", "latitude", "longitude"].forEach((key) => {
    if (comparisonParams.has(key)) apiParams.set(key, comparisonParams.get(key));
  });
  return apiParams;
}

async function loadComparison() {
  comparison$("comparison-error").hidden = true;
  comparison$("comparison-results").hidden = true;
  comparison$("comparison-loading").hidden = false;
  try {
    const response = await fetch(`/api/recommendations?${comparisonApiParams()}`);
    const data = await response.json();
    if (response.status === 401) {
      const next = `${window.location.pathname}${window.location.search}`;
      window.location.replace(`/login?next=${encodeURIComponent(next)}`);
      return;
    }
    if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : data.detail?.message || comparisonText("error"));
    if (!data.recommendations?.length) throw new Error(comparisonText("error"));
    renderComparison(data);
  } catch (error) {
    comparison$("comparison-loading").hidden = true;
    comparison$("comparison-error").textContent = error.message || comparisonText("error");
    comparison$("comparison-error").hidden = false;
  }
}

async function refreshComparison() {
  const button = comparison$("comparison-refresh");
  button.disabled = true;
  button.querySelector("span:last-child").textContent = comparisonText("refreshing");
  try {
    const response = await fetch("/api/refresh", { method: "POST" });
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : comparisonText("error"));
    await loadComparison();
    comparison$("comparison-toast").textContent = comparisonText("refreshed");
    comparison$("comparison-toast").hidden = false;
    window.setTimeout(() => { comparison$("comparison-toast").hidden = true; }, 2600);
  } catch (error) {
    comparison$("comparison-error").textContent = error.message || comparisonText("error");
    comparison$("comparison-error").hidden = false;
  } finally {
    button.disabled = false;
    button.querySelector("span:last-child").textContent = comparisonText("refresh");
  }
}

comparison$("comparison-language").addEventListener("change", (event) => setComparisonLanguage(event.target.value));
comparison$("comparison-refresh").addEventListener("click", refreshComparison);
populateComparisonLanguages();
setComparisonLanguage(comparisonLanguage);
loadComparison();
