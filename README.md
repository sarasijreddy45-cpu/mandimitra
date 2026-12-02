# Mandi Mitra

A mobile friendly MVP that compares nearby mandi modal prices after an estimated transport cost, then gives a simple recent price trend.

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

## Demo mode and data honesty

If the official download is unavailable, the app loads a small **synthetic sample snapshot** so the form, ranking and cost display can still be tried offline. It is clearly labelled as sample data in the page and each API response marks its source as `demo`. Do not use those values to make a sale decision or present them as live mandi prices.

This feed is a current daily snapshot; it does not backfill years of history. The trend uses official dates cached by daily refreshes; with fewer than four dates it reports that history is insufficient.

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
