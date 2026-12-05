const authText = {
  en: {
    farmerSignIn: "Farmer sign in", backToMarkets: "← Market home", accountEyebrow: "FARMER ACCOUNT", title: "Sign in to Mandi Mitra",
    intro: "Use your mobile number and 6-digit PIN to access your farmer account.", signIn: "Sign in",
    createAccount: "Create account", nameLabel: "Your name", namePlaceholder: "Name",
    phoneLabel: "Mobile number", phonePlaceholder: "10-digit mobile number", pinLabel: "6-digit PIN",
    pinPlaceholder: "Enter your 6-digit PIN", prototypeNote: "Prototype sign-in: mobile numbers are not verified. Do not reuse a PIN from another account.",
    submitLogin: "Sign in", submitRegister: "Create farmer account", signOut: "Sign out",
    missingName: "Enter your name.", genericError: "Could not sign in. Check your details and try again.",
    alreadySignedIn: "You are signed in as", signingIn: "Signing in…"
  },
  te: {
    farmerSignIn: "రైతు లాగిన్", backToMarkets: "← మార్కెట్లకు", accountEyebrow: "రైతు ఖాతా", title: "మండి మిత్రలో లాగిన్",
    intro: "మీ మొబైల్ నంబర్, 6 అంకెల PINతో రైతు ఖాతాలోకి వెళ్లండి.", signIn: "లాగిన్",
    createAccount: "ఖాతా సృష్టించండి", nameLabel: "మీ పేరు", namePlaceholder: "పేరు",
    phoneLabel: "మొబైల్ నంబర్", phonePlaceholder: "10 అంకెల మొబైల్ నంబర్", pinLabel: "6 అంకెల PIN",
    pinPlaceholder: "మీ 6 అంకెల PIN ఇవ్వండి", prototypeNote: "ప్రోటోటైప్ లాగిన్: మొబైల్ నంబర్ ధృవీకరించబడదు. వేరే ఖాతా PINను మళ్లీ వాడవద్దు.",
    submitLogin: "లాగిన్", submitRegister: "రైతు ఖాతా సృష్టించండి", signOut: "లాగ్ అవుట్",
    missingName: "మీ పేరు నమోదు చేయండి.", genericError: "లాగిన్ కాలేదు. వివరాలు చూసి మళ్లీ ప్రయత్నించండి.",
    alreadySignedIn: "మీరు ఈ ఖాతాలో లాగిన్ అయ్యారు:", signingIn: "లాగిన్ అవుతోంది…"
  },
  hi: {
    farmerSignIn: "किसान लॉग इन", backToMarkets: "← मंडियों पर जाएँ", accountEyebrow: "किसान खाता", title: "मंडी मित्र में लॉग इन करें",
    intro: "अपने किसान खाते के लिए मोबाइल नंबर और 6 अंकों का PIN डालें।", signIn: "लॉग इन",
    createAccount: "खाता बनाएं", nameLabel: "आपका नाम", namePlaceholder: "नाम",
    phoneLabel: "मोबाइल नंबर", phonePlaceholder: "10 अंकों का मोबाइल नंबर", pinLabel: "6 अंकों का PIN",
    pinPlaceholder: "अपना 6 अंकों का PIN डालें", prototypeNote: "प्रोटोटाइप लॉग इन: मोबाइल नंबर की पुष्टि नहीं होती। किसी दूसरे खाते का PIN दोबारा न रखें।",
    submitLogin: "लॉग इन", submitRegister: "किसान खाता बनाएं", signOut: "लॉग आउट",
    missingName: "अपना नाम डालें।", genericError: "लॉग इन नहीं हुआ। जानकारी जाँचकर फिर कोशिश करें।",
    alreadySignedIn: "आप इस खाते में लॉग इन हैं:", signingIn: "लॉग इन हो रहा है…"
  }
};

Object.entries(window.MandiLanguagePacks || {}).forEach(([code, pack]) => {
  if (pack.auth) authText[code] = { ...authText.en, ...pack.auth };
});

const auth$ = (id) => document.getElementById(id);
let authMode = "login";
let authLanguage = "en";
const requestedNext = new URLSearchParams(window.location.search).get("next");
const authNext = requestedNext && requestedNext.startsWith("/") && !requestedNext.startsWith("//") && !["/", "/login"].includes(requestedNext)
  ? requestedNext
  : "/market";

function authT(key) {
  return authText[authLanguage][key] || authText.en[key] || key;
}

function applyAuthLanguage() {
  authLanguage = authText[auth$("auth-language").value] ? auth$("auth-language").value : "en";
  const locale = window.MandiLanguageCatalog?.[authLanguage];
  document.documentElement.lang = locale?.tag || authLanguage;
  document.documentElement.dir = locale?.dir || "ltr";
  document.querySelectorAll("[data-auth-i18n]").forEach((node) => {
    node.textContent = authT(node.dataset.authI18n);
  });
  document.querySelectorAll("[data-auth-i18n-placeholder]").forEach((node) => {
    node.placeholder = authT(node.dataset.authI18nPlaceholder);
  });
  auth$("auth-submit").querySelector("span:first-child").textContent =
    authT(authMode === "login" ? "submitLogin" : "submitRegister");
}

function populateAuthLanguages() {
  const select = auth$("auth-language");
  const selected = select.value || "en";
  select.replaceChildren();
  Object.entries(window.MandiLanguageCatalog || {}).forEach(([code, locale]) => {
    select.add(new Option(locale.name, code));
  });
  select.value = authText[selected] ? selected : "en";
}

function setAuthMode(mode) {
  authMode = mode === "register" ? "register" : "login";
  auth$("name-field").hidden = authMode !== "register";
  auth$("farmer-name").required = authMode === "register";
  document.querySelectorAll(".auth-tab").forEach((button) => {
    const selected = button.dataset.mode === authMode;
    button.classList.toggle("active", selected);
    button.setAttribute("aria-pressed", String(selected));
  });
  auth$("auth-message").hidden = true;
  applyAuthLanguage();
}

function showAuthMessage(message, isError = false) {
  const node = auth$("auth-message");
  node.textContent = message;
  node.classList.toggle("error", isError);
  node.hidden = false;
}

async function checkExistingSession() {
  try {
    const response = await fetch("/api/auth/me");
    if (!response.ok) return;
    const body = await response.json();
    auth$("signed-in").hidden = false;
    auth$("signed-in-message").textContent = authT("alreadySignedIn") + " " + body.farmer.name;
  } catch (_) {
    // The sign-in form remains usable when session lookup is temporarily unavailable.
  }
}

document.querySelectorAll(".auth-tab").forEach((button) => {
  button.addEventListener("click", () => setAuthMode(button.dataset.mode));
});

auth$("auth-language").addEventListener("change", applyAuthLanguage);

auth$("auth-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const submit = auth$("auth-submit");
  const name = auth$("farmer-name").value.trim();
  if (authMode === "register" && !name) {
    showAuthMessage(authT("missingName"), true);
    return;
  }
  submit.disabled = true;
  submit.querySelector("span:first-child").textContent = authT("signingIn");
  const payload = {
    name,
    phone: auth$("farmer-phone").value,
    pin: auth$("farmer-pin").value
  };
  try {
    const response = await fetch("/api/auth/" + authMode, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail || authT("genericError"));
    window.location.replace(authNext);
  } catch (error) {
    showAuthMessage(error.message || authT("genericError"), true);
  } finally {
    submit.disabled = false;
    applyAuthLanguage();
  }
});

auth$("logout-button").addEventListener("click", async () => {
  await fetch("/api/auth/logout", { method: "POST" });
  auth$("auth-form").hidden = false;
  auth$("signed-in").hidden = true;
  auth$("farmer-pin").value = "";
  setAuthMode("login");
});

populateAuthLanguages();
applyAuthLanguage();
checkExistingSession();
