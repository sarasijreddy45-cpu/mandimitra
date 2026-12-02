"""Mandi Mitra: a small, transparent mandi price comparison MVP."""

from __future__ import annotations

import json
import math
import os
import csv
import html
import io
import re
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
DEFAULT_DB_PATH = Path("/tmp/mandi_cache.sqlite3") if os.getenv("VERCEL") else ROOT / "mandi_cache.sqlite3"
DB_PATH = Path(os.getenv("MANDI_DB_PATH", str(DEFAULT_DB_PATH)))
API_KEY = os.getenv("DATA_GOV_IN_API_KEY", "").strip()
RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
API_URL = f"https://api.data.gov.in/resource/{RESOURCE_ID}"
RESOURCE_PAGE = "https://www.data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi"
ROAD_DISTANCE_FACTOR = 1.25  # straight-line distance -> estimated road distance
MAX_DISTANCE_KM = 300

app = FastAPI(title="Mandi Mitra", description="Compare mandi prices after estimated transport cost")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

# Coordinates are approximate market/district centres for this MVP. Add or correct
# entries after checking with local farmers and mandi operators.
LOCATIONS: dict[str, dict[str, Any]] = {
    "Medchal": {"district": "Medchal–Malkajgiri", "state": "Telangana", "lat": 17.6299, "lon": 78.4814},
    "Hyderabad": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3850, "lon": 78.4867},
    "Rangareddy": {"district": "Rangareddy", "state": "Telangana", "lat": 17.2500, "lon": 78.2500},
    "Siddipet": {"district": "Siddipet", "state": "Telangana", "lat": 18.1018, "lon": 78.8520},
    "Karimnagar": {"district": "Karimnagar", "state": "Telangana", "lat": 18.4386, "lon": 79.1288},
    "Warangal": {"district": "Warangal", "state": "Telangana", "lat": 17.9689, "lon": 79.5941},
    "Nalgonda": {"district": "Nalgonda", "state": "Telangana", "lat": 17.0575, "lon": 79.2690},
    "Khammam": {"district": "Khammam", "state": "Telangana", "lat": 17.2473, "lon": 80.1514},
    "Nizamabad": {"district": "Nizamabad", "state": "Telangana", "lat": 18.6725, "lon": 78.0941},
}

MANDIS: dict[str, dict[str, Any]] = {
    "Medchal": {"district": "Medchal–Malkajgiri", "state": "Telangana", "lat": 17.6299, "lon": 78.4814},
    "Bowenpally": {"district": "Hyderabad", "state": "Telangana", "lat": 17.4897, "lon": 78.4830},
    "Erragadda": {"district": "Hyderabad", "state": "Telangana", "lat": 17.4560, "lon": 78.4300},
    "Shamirpet": {"district": "Medchal–Malkajgiri", "state": "Telangana", "lat": 17.5940, "lon": 78.5730},
    "Siddipet": {"district": "Siddipet", "state": "Telangana", "lat": 18.1018, "lon": 78.8520},
    "Karimnagar": {"district": "Karimnagar", "state": "Telangana", "lat": 18.4386, "lon": 79.1288},
    "Warangal": {"district": "Warangal", "state": "Telangana", "lat": 17.9689, "lon": 79.5941},
    "Jangaon": {"district": "Jangaon", "state": "Telangana", "lat": 17.7260, "lon": 79.1520},
    "Nalgonda": {"district": "Nalgonda", "state": "Telangana", "lat": 17.0575, "lon": 79.2690},
    "Suryapet": {"district": "Suryapet", "state": "Telangana", "lat": 17.1400, "lon": 79.6200},
    "Khammam": {"district": "Khammam", "state": "Telangana", "lat": 17.2473, "lon": 80.1514},
    "Nizamabad": {"district": "Nizamabad", "state": "Telangana", "lat": 18.6725, "lon": 78.0941},
    "Mancherial": {"district": "Mancherial", "state": "Telangana", "lat": 19.3070, "lon": 79.4590},
    "Guntur": {"district": "Guntur", "state": "Andhra Pradesh", "lat": 16.3067, "lon": 80.4365},
    "Vijayawada": {"district": "NTR", "state": "Andhra Pradesh", "lat": 16.5062, "lon": 80.6480},
    "Adilabad": {"district": "Adilabad", "state": "Telangana", "lat": 19.6641, "lon": 78.5320},
    "Vanasthalipuram": {"district": "Rangareddy", "state": "Telangana", "lat": 17.3410, "lon": 78.5620},
    "Gudimalkapur": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3850, "lon": 78.4510},
    "Falaknuma": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3310, "lon": 78.4680},
    "Chevella": {"district": "Rangareddy", "state": "Telangana", "lat": 17.3120, "lon": 78.1360},
    "Mehdipatnam": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3930, "lon": 78.4320},
    "Mahboob Mansion": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3610, "lon": 78.4810},
    "L B Nagar": {"district": "Rangareddy", "state": "Telangana", "lat": 17.3460, "lon": 78.5580},
    "Saroornagar": {"district": "Rangareddy", "state": "Telangana", "lat": 17.3500, "lon": 78.5260},
    "Sattupalli": {"district": "Khammam", "state": "Telangana", "lat": 17.2190, "lon": 80.8690},
    "Vantamamidi": {"district": "Siddipet", "state": "Telangana", "lat": 18.1120, "lon": 78.8460},
    "Mahabubnagar": {"district": "Mahbubnagar", "state": "Telangana", "lat": 16.7370, "lon": 78.0080},
    "Venkateswarnagar": {"district": "Nalgonda", "state": "Telangana", "lat": 17.0575, "lon": 79.2690},
    "Boath": {"district": "Adilabad", "state": "Telangana", "lat": 19.2300, "lon": 78.4300},
    "Nuguru Charla": {"district": "Bhadradri Kothagudem", "state": "Telangana", "lat": 17.5600, "lon": 80.8800},
    "Bhainsa": {"district": "Nirmal", "state": "Telangana", "lat": 19.1000, "lon": 77.9600},
    "Zaheerabad": {"district": "Sangareddy", "state": "Telangana", "lat": 17.6800, "lon": 77.6100},
    "Badepally": {"district": "Mahbubnagar", "state": "Telangana", "lat": 16.7400, "lon": 78.1100},
    "Luxettipet": {"district": "Mancherial", "state": "Telangana", "lat": 18.8700, "lon": 79.9200},
    "Bellampally": {"district": "Mancherial", "state": "Telangana", "lat": 19.0600, "lon": 79.4900},
    "Kesamudram": {"district": "Mahabubabad", "state": "Telangana", "lat": 17.5900, "lon": 79.8900},
    "Wanaparthy": {"district": "Wanaparthy", "state": "Telangana", "lat": 16.3700, "lon": 78.0600},
    "Nagarkurnool": {"district": "Nagarkurnool", "state": "Telangana", "lat": 16.4800, "lon": 78.3200},
}

MARKET_ALIASES = {
    "mahboob manison": "Mahboob Mansion",
    "pavilion ground khammam": "Khammam",
    "sattupalli ramalayam": "Sattupalli",
}

CROPS: dict[str, dict[str, str]] = {
    "tomato": {"label": "Tomato", "api_name": "Tomato"},
    "onion": {"label": "Onion", "api_name": "Onion"},
    "green_chilli": {"label": "Green chilli", "api_name": "Green Chilli"},
    "paddy": {"label": "Paddy", "api_name": "Paddy(Dhan)(Common)"},
    "maize": {"label": "Maize", "api_name": "Maize"},
    "groundnut": {"label": "Groundnut", "api_name": "Groundnut"},
    "turmeric": {"label": "Turmeric", "api_name": "Turmeric"},
}

ALIASES = {
    "tomato": "tomato", "టమాటా": "tomato", "టమాట": "tomato", "टमाटर": "tomato",
    "onion": "onion", "ఉల్లిపాయ": "onion", "ఉల్లిగడ్డ": "onion", "प्याज": "onion", "प्याज़": "onion",
    "green chilli": "green_chilli", "green chili": "green_chilli", "మిర్చి": "green_chilli", "పచ్చిమిర్చి": "green_chilli", "हरी मिर्च": "green_chilli", "मिर्च": "green_chilli",
    "paddy": "paddy", "rice": "paddy", "వరి": "paddy", "धान": "paddy", "चावल": "paddy",
    "maize": "maize", "corn": "maize", "మొక్కజొన్న": "maize", "मक्का": "maize",
    "groundnut": "groundnut", "peanut": "groundnut", "వేరుశెనగ": "groundnut", "मूंगफली": "groundnut",
    "turmeric": "turmeric", "పసుపు": "turmeric", "हल्दी": "turmeric",
}


def connect_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS prices (
        id INTEGER PRIMARY KEY,
        crop TEXT NOT NULL,
        mandi TEXT NOT NULL,
        state TEXT NOT NULL,
        district TEXT NOT NULL,
        price_date TEXT NOT NULL,
        min_price REAL,
        max_price REAL,
        modal_price REAL NOT NULL,
        source TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        UNIQUE(crop, mandi, price_date, source)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS metadata (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )""")
    db.commit()
    return db


def seed_demo_data() -> None:
    """Create explicitly labelled sample records so the interface works offline."""
    baselines = {
        "tomato": {"Medchal": 1550, "Bowenpally": 1720, "Erragadda": 1640, "Shamirpet": 1480, "Warangal": 1830, "Siddipet": 1780},
        "onion": {"Medchal": 2100, "Bowenpally": 2250, "Erragadda": 2200, "Shamirpet": 2050, "Warangal": 2310, "Siddipet": 2180},
        "green_chilli": {"Medchal": 3900, "Bowenpally": 4200, "Erragadda": 4050, "Shamirpet": 3850, "Warangal": 4340, "Siddipet": 4150},
        "paddy": {"Medchal": 2250, "Bowenpally": 2290, "Erragadda": 2260, "Shamirpet": 2210, "Warangal": 2330, "Siddipet": 2300},
        "maize": {"Medchal": 2050, "Bowenpally": 2140, "Erragadda": 2090, "Shamirpet": 2000, "Warangal": 2180, "Siddipet": 2120},
        "groundnut": {"Medchal": 5700, "Bowenpally": 5850, "Erragadda": 5780, "Shamirpet": 5600, "Warangal": 5920, "Siddipet": 5810},
        "turmeric": {"Medchal": 6800, "Bowenpally": 7040, "Erragadda": 6950, "Shamirpet": 6700, "Warangal": 7120, "Siddipet": 7010},
    }
    # Small synthetic movements are only for trying the UI; every result carries
    # source=demo and the page shows a prominent sample-data notice.
    db = connect_db()
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    for crop, markets in baselines.items():
        for mandi, base in markets.items():
            for age in range(13, -1, -1):
                day = date.today() - timedelta(days=age)
                wave = (((age * 7 + len(mandi) * 3 + len(crop)) % 9) - 4) * 0.009
                drift = (13 - age) * (0.0015 if (len(mandi) + len(crop)) % 2 else -0.001)
                modal = round(base * (1 + wave + drift))
                db.execute("""INSERT OR IGNORE INTO prices
                    (crop, mandi, state, district, price_date, min_price, max_price, modal_price, source, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'demo', ?)""",
                    (crop, mandi, MANDIS[mandi]["state"], MANDIS[mandi]["district"], day.isoformat(),
                     round(modal * .93), round(modal * 1.07), modal, now))
    db.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES('demo_snapshot_created',?)", (now,))
    db.commit()
    db.close()


def parse_price_date(value: str) -> str:
    value = (value or "").strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"Unsupported arrival date: {value}")


def number(value: Any) -> float | None:
    try:
        result = float(str(value).replace(",", "").strip())
        return result if math.isfinite(result) and result > 0 else None
    except (TypeError, ValueError):
        return None


def official_download_url() -> str:
    """Use a personal key when supplied, otherwise follow the official page's CSV link."""
    params: dict[str, str] = {"offset": "0", "limit": "all", "format": "csv"}
    if API_KEY:
        params["api-key"] = API_KEY
        return f"{API_URL}?{urllib.parse.urlencode(params)}"

    page_request = urllib.request.Request(RESOURCE_PAGE, headers={"User-Agent": "MandiMitra/0.1"})
    with urllib.request.urlopen(page_request, timeout=20) as response:
        page = response.read().decode("utf-8", "replace")
    page = html.unescape(page).replace("\\u002F", "/")
    match = re.search(rf"api\.data\.gov\.in/resource/{re.escape(RESOURCE_ID)}\?api-key=([^&\"\\]+)", page, re.I)
    if not match:
        raise RuntimeError("The official resource page did not provide a CSV download URL.")
    params["api-key"] = match.group(1)
    return f"{API_URL}?{urllib.parse.urlencode(params)}"


def fetch_current_snapshot() -> list[dict[str, str]]:
    request = urllib.request.Request(
        official_download_url(),
        headers={"User-Agent": "MandiMitra/0.1", "Accept": "text/csv"},
    )
    with urllib.request.urlopen(request, timeout=40) as response:
        content = response.read().decode("utf-8-sig", "replace")
    return list(csv.DictReader(io.StringIO(content)))


def field_value(row: dict[str, Any], *names: str) -> str:
    lowered = {str(key).casefold(): value for key, value in row.items()}
    for name in names:
        value = lowered.get(name.casefold())
        if value is not None:
            return str(value).strip()
    return ""


def normalized_name(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", value.casefold())).strip()


def crop_from_official_name(value: str) -> str | None:
    normalized = normalized_name(value)
    if normalized in {"green chili", "green chilli", "green chilly", "green chillies"}:
        return "green_chilli"
    for crop_id, crop in CROPS.items():
        if normalized in {normalized_name(crop["label"]), normalized_name(crop["api_name"])}:
            return crop_id
    return None


def canonical_mandi(value: str) -> str | None:
    normalized = normalized_name(value)
    if normalized in MARKET_ALIASES:
        return MARKET_ALIASES[normalized]
    stripped = re.sub(r"\b(apmc|rbz|rythu bazar)\b", " ", normalized)
    stripped = re.sub(r"\s+", " ", stripped).strip()
    if stripped in MARKET_ALIASES:
        return MARKET_ALIASES[stripped]
    for mandi in MANDIS:
        if normalized_name(mandi) == stripped:
            return mandi
    return None


def refresh_cache() -> dict[str, Any]:
    try:
        records = fetch_current_snapshot()
    except (urllib.error.URLError, TimeoutError, OSError, RuntimeError, csv.Error) as exc:
        # Avoid returning a request URL because it can contain an API key.
        return {
            "ok": False,
            "updated": 0,
            "message": "Could not download the official data.gov.in snapshot. Check the connection or configure a personal API key.",
            "error_type": type(exc).__name__,
        }

    updated = 0
    markets: set[str] = set()
    dates: set[str] = set()
    db = connect_db()
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    allowed_states = {"telangana", "andhra pradesh"}
    for row in records:
        state = field_value(row, "State", "state")
        if state.casefold() not in allowed_states:
            continue
        crop = crop_from_official_name(field_value(row, "Commodity", "commodity"))
        mandi = canonical_mandi(field_value(row, "Market", "market"))
        if not crop or not mandi or MANDIS[mandi]["state"].casefold() != state.casefold():
            continue  # Markets without known coordinates are not assigned guessed locations.
        modal = number(field_value(row, "Modal_x0020_Price", "modal_price"))
        if modal is None:
            continue
        try:
            row_date = parse_price_date(field_value(row, "Arrival_Date", "arrival_date"))
        except ValueError:
            continue
        low = number(field_value(row, "Min_x0020_Price", "min_price"))
        high = number(field_value(row, "Max_x0020_Price", "max_price"))
        db.execute("""INSERT INTO prices
            (crop, mandi, state, district, price_date, min_price, max_price, modal_price, source, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'data.gov.in', ?)
            ON CONFLICT(crop, mandi, price_date, source) DO UPDATE SET
            min_price=excluded.min_price, max_price=excluded.max_price,
            modal_price=excluded.modal_price, updated_at=excluded.updated_at""",
            (crop, mandi, state, MANDIS[mandi]["district"], row_date, low, high, modal, stamp))
        updated += 1
        markets.add(mandi)
        dates.add(row_date)
    db.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES('last_refresh',?)", (stamp,))
    db.commit()
    db.close()
    return {
        "ok": updated > 0,
        "updated": updated,
        "markets": len(markets),
        "data_as_of": max(dates) if dates else None,
        "message": "Official daily prices cached." if updated else "The official snapshot had no rows for the configured crops and markets.",
    }


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    delta_p, delta_l = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(delta_p / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(delta_l / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def trend_for(rows: list[sqlite3.Row]) -> dict[str, Any]:
    # One modal price per available arrival date. Repeated refreshes replace rows.
    points = sorted({row["price_date"]: float(row["modal_price"]) for row in rows}.items())
    if len(points) < 4:
        return {"direction": "insufficient", "change_pct": None, "days": len(points)}
    points = points[-14:]
    midpoint = max(1, len(points) - min(7, len(points) // 2))
    previous = [p for _, p in points[:midpoint]]
    recent = [p for _, p in points[midpoint:]]
    if not previous or not recent:
        return {"direction": "insufficient", "change_pct": None, "days": len(points)}
    change = (sum(recent) / len(recent) - sum(previous) / len(previous)) / (sum(previous) / len(previous)) * 100
    direction = "rising" if change > 1.5 else "falling" if change < -1.5 else "steady"
    return {"direction": direction, "change_pct": round(change, 1), "days": len(points)}


@app.on_event("startup")
def startup() -> None:
    seed_demo_data()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/crops")
def get_crops() -> list[dict[str, str]]:
    return [{"id": key, "name": crop["label"]} for key, crop in CROPS.items()]


@app.get("/api/locations")
def get_locations() -> list[dict[str, Any]]:
    return [{"name": name, **details} for name, details in LOCATIONS.items()]


@app.get("/api/status")
def get_status() -> dict[str, Any]:
    db = connect_db()
    counts = {row["source"]: row["n"] for row in db.execute("SELECT source, COUNT(*) AS n FROM prices GROUP BY source")}
    last = db.execute("SELECT value FROM metadata WHERE key='last_refresh'").fetchone()
    db.close()
    official = counts.get("data.gov.in", 0) > 0
    return {
        "mode": "official" if official else "demo",
        "api_key_configured": bool(API_KEY),
        "last_refresh": last["value"] if last else None,
        "official_rows": counts.get("data.gov.in", 0),
        "demo_rows": counts.get("demo", 0),
        "message": "Official data cached from data.gov.in." if official else "Illustrative sample prices are shown. Refresh to download the official daily snapshot; a personal API key is a fallback if the public download is unavailable.",
    }


@app.post("/api/refresh")
def refresh() -> dict[str, Any]:
    return refresh_cache()


@app.get("/api/recommendations")
def recommendations(
    crop: str = Query(...),
    quantity: float = Query(..., gt=0, le=10000),
    location: str = Query(...),
    transport_rate: float = Query(1.5, ge=0, le=100),
) -> dict[str, Any]:
    crop_id = ALIASES.get(crop.strip().casefold(), crop.strip().casefold())
    if crop_id not in CROPS:
        raise HTTPException(status_code=422, detail="Choose one of the supported crops.")
    place_key = next((key for key in LOCATIONS if key.casefold() == location.strip().casefold()), None)
    if not place_key:
        raise HTTPException(status_code=422, detail={"message": "Choose a supported village or district centre.", "locations": list(LOCATIONS)})
    place = LOCATIONS[place_key]
    db = connect_db()
    official_rows = db.execute("SELECT COUNT(*) n FROM prices WHERE crop=? AND source='data.gov.in'", (crop_id,)).fetchone()["n"]
    source = "data.gov.in" if official_rows else "demo"
    all_rows = db.execute("SELECT * FROM prices WHERE crop=? AND source=? ORDER BY price_date", (crop_id, source)).fetchall()
    db.close()

    by_market: dict[str, list[sqlite3.Row]] = {}
    for row in all_rows:
        if row["mandi"] in MANDIS:
            by_market.setdefault(row["mandi"], []).append(row)
    items: list[dict[str, Any]] = []
    for mandi, rows in by_market.items():
        market = MANDIS[mandi]
        road_distance = haversine_km(place["lat"], place["lon"], market["lat"], market["lon"]) * ROAD_DISTANCE_FACTOR
        if road_distance > MAX_DISTANCE_KM:
            continue
        display_distance_km = round(road_distance)
        latest = rows[-1]
        price = float(latest["modal_price"])
        transport_per_quintal = display_distance_km * transport_rate
        transport_total = transport_per_quintal * quantity
        gross = price * quantity
        net = gross - transport_total
        items.append({
            "mandi": mandi,
            "district": market["district"],
            "state": market["state"],
            "distance_km": display_distance_km,
            "price_date": latest["price_date"],
            "modal_price": round(price, 2),
            "gross_total": round(gross),
            "transport_cost": round(transport_total),
            "net_total": round(net),
            "net_per_quintal": round(net / quantity, 2),
            "trend": trend_for(rows),
            "source": source,
        })
    items.sort(key=lambda item: item["net_total"], reverse=True)
    if not items:
        raise HTTPException(status_code=404, detail="No price records found for nearby mandis. Refresh the cache or try another location.")
    best = items[0]
    direction = best["trend"]["direction"]
    if direction == "rising":
        signal = "Prices have been rising. Consider checking again in 2–3 days before deciding."
        signal_code = "rising"
    elif direction == "falling":
        signal = "Prices have been falling. Selling soon may be worth considering."
        signal_code = "falling"
    elif direction == "steady":
        signal = "Prices have been fairly steady. Compare today's net returns and your storage costs."
        signal_code = "steady"
    else:
        signal = "There is not enough recent price history for a trend signal."
        signal_code = "insufficient"
    return {
        "crop": CROPS[crop_id]["label"],
        "quantity": quantity,
        "quantity_unit": "quintals",
        "location": place_key,
        "transport_rate": transport_rate,
        "transport_rate_unit": "₹/km/quintal",
        "distance_method": "Estimated road distance (straight-line distance × 1.25)",
        "source": source,
        "data_as_of": max(item["price_date"] for item in items),
        "signal": {"code": signal_code, "text": signal, "market": best["mandi"]},
        "recommendations": items,
    }
