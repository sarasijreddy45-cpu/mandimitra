 number:9999999999
password:123456
# Mandi Mitra

A mobile friendly MVP that compares nearby mandi modal prices after an estimated transport cost, then gives a simple recent price trend.

The location form follows a State → District → Village sequence. It includes all 36 Indian states and union territories, all 790 districts, and a searchable, scrollable village list for Andhra Pradesh and Telangana. After a farmer selects a state, the page asks whether to use that state's language or English. Telugu and Hindi are supported; states whose language is not translated yet show English as the available choice. Farmers can also change the language manually. The MVP's full interface translations are currently English, Telugu and Hindi. Selecting a village collapses the village list into a dropdown so it can be changed again later. Village and district selections use the district centre for distance estimates; GPS can refine that point. The crop picker supports 22 products: tomato, onion, green and red chilli, paddy, maize, groundnut, turmeric, cotton, red/green/black gram, soybean, jowar, bajra, castor seed, sesame, sunflower, Bengal gram, banana, mango and potato.

The bundled geography index is sourced from the Ministry of Panchayati Raj's [Local Government Directory](https://www.data.gov.in/catalog/local-government-directory-lgd), snapshot dated 5 December 2026. It contains 29,407 AP and Telangana villages. District-centre coordinates are approximate and use [Open Admin Data's India administrative divisions](https://github.com/open-admin-data/india-administrative-divisions) where available (CC BY 4.0); the directory itself is licensed under [GODL-India](https://data.gov.in/government-open-data-license-india). The geography files under `static/data/` are cached snapshots so location selection works without a live government request.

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

The Telangana district names follow the [Government of Telangana district directory](https://www.telangana.gov.in/district-web-directory/). For official commodity labels that vary in spelling, the import normalizes known aliases before caching.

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

## Demo mode and data honesty

If the official download is unavailable, the app loads a small **synthetic sample snapshot** so the form, ranking and cost display can still be tried offline. It is clearly labelled as sample data in the page and each API response marks its source as `demo`. Do not use those values to make a sale decision or present them as live mandi prices.

This feed is a current daily snapshot; it does not backfill years of history. The trend uses official dates cached by daily refreshes; with fewer than four dates it reports that history is insufficient.

## How the estimate works

- **Gross value** = latest modal price × quantity in quintals.
- **Estimated road distance** = straight-line distance between the selected district centre (or browser location, when permitted) and mandi coordinates × 1.25. Browser coordinates are sent only for that comparison and are not stored.
- **Transport estimate** = estimated road km × the farmer's ₹/km/quintal assumption × quintals.
- **Estimated net return** = gross value − transport estimate.
- The default transport rate is ₹1.50/km/quintal and can be changed on the form. Replace this assumption after asking local farmers or transporters about their actual truck rates.
- For the selected district and crop, the app first selects up to five nearest mandis that have price records, using estimated road distance. It then ranks those nearby choices by estimated net return. The trend compares recent cached observations with prior observations, over up to 14 available dates.

## Voice and language

The interface offers English, Hindi, Telugu, Assamese, Bengali, Gujarati, Kannada, Konkani, Khasi, Mizo, Malayalam, Meitei/Manipuri, Marathi, Nepali, Odia, Punjabi, Tamil and Urdu. After a state is selected, the farmer is asked whether to continue in that state's primary language or English; the language is not changed automatically. States whose administration uses English as the primary official language retain English as the state-language choice. Some secondary wording and browser voice recognition may fall back to English or may not be supported on every device. The microphone button uses the browser's built-in Web Speech API when available; voice input only fills the form fields, and the farmer can correct them before comparing.

## Farmer sign-in prototype

The site root (`/`) always opens `/login`. After sign-in, farmers go to the protected market page at `/market`; direct visits to `/market` also require a signed-in session. The crop picker supports searching product names. The login page provides account creation and sign-in with a mobile number and six-digit PIN. The shared sample account is mobile `9999999999`, PIN `123456`; anyone may use it, so do not enter personal information in that account. Other PINs are stored as PBKDF2 hashes, sessions use HttpOnly cookies, and repeated failed PIN attempts are temporarily limited. Phone ownership is not verified because this MVP has no SMS/OTP provider. On Vercel, the app currently uses temporary SQLite storage, so farmer accounts and sessions can be lost when an instance restarts. Connect a persistent database and phone verification before using this with real farmer accounts or personal data.

## MVP limits and next steps

- Market coordinates and district centres are approximate; the road-distance multiplier is a rough estimate, not route navigation.
- The current market list is deliberately small. Add verified mandi coordinates to `MANDIS` before expanding the coverage; unknown markets are skipped instead of being assigned made-up coordinates.
- Price comparison is currently limited to configured mandis in Telangana and nearby Andhra Pradesh. Other states and districts can be selected, but the app will explain that mandi price coverage is not available there yet.
- Some newer districts do not have a bundled district-centre coordinate. For those districts, use GPS; village names by themselves do not provide exact coordinates.
- Prices can be delayed, and variety, grade, quality, commissions, mandi fees, loading/unloading, vehicle capacity and bargaining affect the amount received.
- Price trends are descriptive, not a forecast or a promise that waiting will earn more. Storage cost, spoilage and urgency are not included.
- Validate the transport-rate assumption and the supported locations with 2–3 farmers or an FPO before relying on the ranking.
- A full marketplace was left out because trader onboarding and transaction support need local validation first.
