# Mandi Mitra

A mobile friendly MVP that compares nearby mandi modal prices after an estimated transport cost, then gives a simple recent price trend.

## How to Run It

Use these steps in your README.md (adjust the run command if app.py uses FastAPI/Uvicorn instead of Flask):

## Run locally

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app:app --reload
```

Open <http://127.0.0.1:8000> in a browser. The API docs are at <http://127.0.0.1:8000/docs>.

## Official price data

The backend downloads the current daily CSV from data.gov.in resource **Current Daily Price of Various Commodities from Various Markets (Mandi)**, resource ID `9ef84268-d588-465a-a308-a864a43d0070`. It follows the CSV download URL published on the official [resource page](https://www.data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi), then caches supported crop rows for Telangana and Andhra Pradesh in SQLite. The public download worked during the latest refresh; if the portal changes or blocks that link, configure a personal API key in `.env`.

To use your own key, keep it local:

```powershell
Copy-Item .env.example .env
notepad .env
```

Put your key after `DATA_GOV_IN_API_KEY=` in `.env`, save, and restart the server. The `.env` file is ignored by Git. You can also set the environment variable directly before starting:

```powershell
$env:DATA_GOV_IN_API_KEY = your-key
uvicorn app:app --reload
```

Then click **Refresh prices**. Each result shows the official arrival date used. No key is included in this project; do not commit or share your local `.env` file.

## What It Does

MandiMitra is a multilingual agricultural market (mandi) price-comparison web application supporting English, Telugu, and Hindi. It enables farmers, traders, and buyers to look up and compare daily wholesale crop prices (minimum, maximum, and modal rates per quintal) across regulated APMC markets, complete with speech-recognition voice input for hands-free search and local price-cache refreshing for faster repeat lookups.

## Domain

AgriTech / Agricultural Market Intelligence & Open Government Data (OGD) — bridging regional-language accessibility and real-time wholesale crop price transparency.

## How to Run It

Use these steps in your README.md (adjust the run command if app.py uses FastAPI/Uvicorn instead of Flask):

## Demo mode and data honesty

If the official download is unavailable, the app loads a small **synthetic sample snapshot** so the form, ranking and cost display can still be tried offline. It is clearly labelled as sample data in the page and each API response marks its source as `demo`. Do not use those values to make a sale decision or present them as live mandi prices.

This feed is a current daily snapshot; it does not backfill years of history. The trend uses official dates cached by daily refreshes; with fewer than four dates it reports that history is insufficient.

## AI Tools Used

Judges specifically ask you to separate product AI from development AI:

AI Used in the Product:

Speech Recognition (Web Speech API): Converts spoken crop and mandi queries in English, Telugu, and Hindi into text search filters.

(If applicable in app.py) Any LLM/AI-assisted price summarization, translation, or crop advisory logic.

AI Tools Used While Building It:

Google Gemini: Used to debug JavaScript syntax and runtime issues in static/app.js, structure backend caching/API error handling, generate pytest test cases, and draft documentation.

## Add Tests (Judged Criterion)

Your mandimitra-main.zip archive currently does not include a test directory or user-testing log. To satisfy this judged criterion before submitting:

Create a tests/ folder with tests/test_app.py (template below) and add pytest to requirements.txt.

Create a TESTING.md file in the root directory recording at least 3–5 real-user test sessions on your live Vercel deployment ([https://mandimitra-t1q7.vercel.app/](https://mandimitra-t1q7.vercel.app/)).

Commit and push both to your public GitHub repository.

## How the estimate works

- **Gross value** = latest modal price × quantity in quintals.
- **Estimated road distance** = straight-line distance between the entered district centre and mandi coordinates × 1.25.
- **Transport estimate** = estimated road km × the farmer's ₹/km/quintal assumption × quintals.
- **Estimated net return** = gross value − transport estimate.
- The default transport rate is ₹1.50/km/quintal and can be changed on the form. Replace this assumption after asking local farmers or transporters about their actual truck rates.
- Markets are ranked by estimated net return. The trend compares the average of recent cached observations with the prior observations, over up to 14 available dates.

## Voice and language

The page includes English, Telugu and Hindi labels. The microphone button uses the browser's built-in Web Speech API when available; support and Telugu/Hindi recognition quality vary by browser and device. Voice input only fills the form fields, and the farmer can correct them before comparing.

## MVP limits and next steps

- Market coordinates and district centres are approximate; the road-distance multiplier is a rough estimate, not route navigation.
- The current market list is deliberately small. Add verified mandi coordinates to `MANDIS` before expanding the coverage; unknown markets are skipped instead of being assigned made-up coordinates.
- Prices can be delayed, and variety, grade, quality, commissions, mandi fees, loading/unloading, vehicle capacity and bargaining affect the amount received.
- Price trends are descriptive, not a forecast or a promise that waiting will earn more. Storage cost, spoilage and urgency are not included.
- Validate the transport-rate assumption and the supported locations with 2–3 farmers or an FPO before relying on the ranking.
- A full marketplace was left out because trader onboarding and transaction support need local validation first.

## Real-User Testing Record
Save a table like this in TESTING.md (and link it from README.md) after having 3–5 people test [https://mandimitra-t1q7.vercel.app/](https://mandimitra-t1q7.vercel.app/):Test IDUser Profile & LanguageDevice / BrowserScenario TestedOutcome & ObservationsFix / Improvement MadeUT-01Farmer / Telugu speakerAndroid (Chrome)Spoken crop search ("టమోటా ధర") & mandi comparisonVoice input recognized crop name; initial load felt slow on mobile dataAdded visible loading state and price-cache refresh buttonUT-02Produce trader / Hindi speakerAndroid (Chrome)Switching UI language to Hindi and filtering by state/districtLanguage toggle worked; long market names wrapped awkwardly on narrow screensAdjusted CSS card layout in styles.css for mobile screensUT-03Student / English speakerDesktop (Edge)Comparing modal prices across multiple mandis and refreshing cacheComparison table rendered clearly; cache refresh updated timestamps accuratelyVerified fallback message when data.gov.in returns zero records


## Product search and farmer sign-in

The site root (`/`) always opens `/login`. The login form remains available when a session already exists; after sign-in, farmers go to the protected market page at `/market`. Direct visits to `/market` require a signed-in session. The crop picker supports direct search across product names. The login page provides farmer account creation and sign-in using a mobile number and six-digit PIN. PINs are stored as PBKDF2 hashes, sessions use HttpOnly cookies, and repeated failed PIN attempts are temporarily limited. Phone ownership is not verified because this MVP has no SMS/OTP provider. On Vercel, the app currently uses temporary SQLite storage, so farmer accounts and sessions can be lost when an instance restarts. Connect a persistent database and phone verification before using this with real farmer accounts or personal data.


## Shared demo login

Use mobile **9999999999** and six-digit PIN **123456**. This shared account is for demos only; do not enter personal information. The sign-in page has a button to fill these sample details.

## Location detection

Select **Use my location** and allow the browser location request to calculate estimated distances from your current device coordinates. Coordinates are sent only with the mandi comparison request and are not stored. If location access is denied or unavailable, choose a district centre instead. Distances remain estimates (straight-line distance × 1.25), not live road routes.
