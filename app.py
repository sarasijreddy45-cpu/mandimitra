"""Mandi Mitra: a small, transparent mandi price comparison MVP."""

from __future__ import annotations

import json
import math
import os
import csv
import hashlib
import html
import io
import re
import secrets
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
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
NEARBY_MANDI_LIMIT = 5
DEMO_FARMER_PHONE = "9999999999"
DEMO_FARMER_PIN = "123456"
DEMO_SESSION_TOKEN = "mandi-mitra-shared-demo-session-v1"

app = FastAPI(title="Mandi Mitra", description="Compare mandi prices after estimated transport cost")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

# Coordinates are approximate market/district centres for this MVP. Add or correct
# entries after checking with local farmers and mandi operators.
LOCATIONS: dict[str, dict[str, Any]] = {
    "Adilabad": {"district": "Adilabad", "state": "Telangana", "lat": 19.6641, "lon": 78.5320},
    "Bhadradri Kothagudem": {"district": "Bhadradri Kothagudem", "state": "Telangana", "lat": 17.5510, "lon": 80.6190},
    "Hanumakonda": {"district": "Hanumakonda", "state": "Telangana", "lat": 18.0066, "lon": 79.5588},
    "Hyderabad": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3850, "lon": 78.4867},
    "Jagtial": {"district": "Jagtial", "state": "Telangana", "lat": 18.7947, "lon": 78.9166},
    "Jangaon": {"district": "Jangaon", "state": "Telangana", "lat": 17.7260, "lon": 79.1520},
    "Jayashankar Bhupalpally": {"district": "Jayashankar Bhupalpally", "state": "Telangana", "lat": 18.4300, "lon": 79.8600},
    "Jogulamba Gadwal": {"district": "Jogulamba Gadwal", "state": "Telangana", "lat": 16.2333, "lon": 77.8050},
    "Kamareddy": {"district": "Kamareddy", "state": "Telangana", "lat": 18.3210, "lon": 78.3370},
    "Karimnagar": {"district": "Karimnagar", "state": "Telangana", "lat": 18.4386, "lon": 79.1288},
    "Khammam": {"district": "Khammam", "state": "Telangana", "lat": 17.2473, "lon": 80.1514},
    "Kumuram Bheem": {"district": "Kumuram Bheem", "state": "Telangana", "lat": 19.3600, "lon": 79.2800},
    "Mahabubabad": {"district": "Mahabubabad", "state": "Telangana", "lat": 17.5970, "lon": 80.0050},
    "Mahabubnagar": {"district": "Mahabubnagar", "state": "Telangana", "lat": 16.7370, "lon": 78.0080},
    "Mancherial": {"district": "Mancherial", "state": "Telangana", "lat": 19.3070, "lon": 79.4590},
    "Medak": {"district": "Medak", "state": "Telangana", "lat": 18.0460, "lon": 78.2630},
    "Medchal-Malkajgiri": {"district": "Medchal-Malkajgiri", "state": "Telangana", "lat": 17.6299, "lon": 78.4814},
    "Mulugu": {"district": "Mulugu", "state": "Telangana", "lat": 18.1900, "lon": 79.9400},
    "Nagarkurnool": {"district": "Nagarkurnool", "state": "Telangana", "lat": 16.4800, "lon": 78.3200},
    "Nalgonda": {"district": "Nalgonda", "state": "Telangana", "lat": 17.0575, "lon": 79.2690},
    "Narayanpet": {"district": "Narayanpet", "state": "Telangana", "lat": 16.7470, "lon": 77.4950},
    "Nirmal": {"district": "Nirmal", "state": "Telangana", "lat": 19.0965, "lon": 78.3440},
    "Nizamabad": {"district": "Nizamabad", "state": "Telangana", "lat": 18.6725, "lon": 78.0941},
    "Peddapalli": {"district": "Peddapalli", "state": "Telangana", "lat": 18.6150, "lon": 79.3790},
    "Rajanna Sircilla": {"district": "Rajanna Sircilla", "state": "Telangana", "lat": 18.3880, "lon": 78.8100},
    "Rangareddy": {"district": "Rangareddy", "state": "Telangana", "lat": 17.2500, "lon": 78.2500},
    "Sangareddy": {"district": "Sangareddy", "state": "Telangana", "lat": 17.6230, "lon": 78.0860},
    "Siddipet": {"district": "Siddipet", "state": "Telangana", "lat": 18.1018, "lon": 78.8520},
    "Suryapet": {"district": "Suryapet", "state": "Telangana", "lat": 17.1400, "lon": 79.6200},
    "Vikarabad": {"district": "Vikarabad", "state": "Telangana", "lat": 17.3380, "lon": 77.9040},
    "Wanaparthy": {"district": "Wanaparthy", "state": "Telangana", "lat": 16.3700, "lon": 78.0600},
    "Warangal": {"district": "Warangal", "state": "Telangana", "lat": 17.9689, "lon": 79.5941},
    "Yadadri Bhuvanagiri": {"district": "Yadadri Bhuvanagiri", "state": "Telangana", "lat": 17.5150, "lon": 78.8860},
}

LOCATION_ALIASES = {
    "medchal": "Medchal-Malkajgiri",
    "kumuram bheem asifabad": "Kumuram Bheem",
    "komaram bheem asifabad": "Kumuram Bheem",
    "asifabad": "Kumuram Bheem",
    "yadadri bhongir": "Yadadri Bhuvanagiri",
}


def normalize_location_name(value: str) -> str:
    return "".join(character for character in value.casefold() if character.isalnum())


try:
    GEOGRAPHY = json.loads((ROOT / "static" / "data" / "india-geography.json").read_text(encoding="utf-8"))
    VILLAGE_DATA = json.loads((ROOT / "static" / "data" / "ap-telangana-villages.json").read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError):
    GEOGRAPHY = {"states": [], "districts": []}
    VILLAGE_DATA = {"villages": []}

STATES_BY_CODE = {str(item["code"]): item for item in GEOGRAPHY.get("states", [])}
DISTRICTS_BY_CODE = {str(item["code"]): item for item in GEOGRAPHY.get("districts", [])}
VILLAGES_BY_DISTRICT: dict[str, list[dict[str, str]]] = {}
for village in VILLAGE_DATA.get("villages", []):
    VILLAGES_BY_DISTRICT.setdefault(str(village["districtCode"]), []).append(village)


def coordinates_for_district(district: dict[str, Any]) -> dict[str, float] | None:
    state_name = str(district.get("state", ""))
    district_name = str(district.get("name", ""))
    wanted = normalize_location_name(district_name)
    for name, point in LOCATIONS.items():
        if normalize_location_name(name) == wanted and point.get("state", "").casefold() == state_name.casefold():
            return {"lat": float(point["lat"]), "lon": float(point["lon"])}
    latitude = district.get("latitude")
    longitude = district.get("longitude")
    if latitude is not None and longitude is not None:
        return {"lat": float(latitude), "lon": float(longitude)}
    return None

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

CROPS: dict[str, dict[str, Any]] = {
    "tomato": {"label": "Tomato", "api_name": "Tomato"},
    "onion": {"label": "Onion", "api_name": "Onion"},
    "green_chilli": {"label": "Green chilli", "api_name": "Green Chilli", "api_aliases": ["Green Chili", "Green Chilly"]},
    "paddy": {"label": "Paddy", "api_name": "Paddy(Dhan)(Common)"},
    "maize": {"label": "Maize", "api_name": "Maize"},
    "groundnut": {"label": "Groundnut", "api_name": "Groundnut"},
    "turmeric": {"label": "Turmeric", "api_name": "Turmeric"},
    "cotton": {"label": "Cotton", "api_name": "Cotton"},
    "red_chilli": {"label": "Red chilli", "api_name": "Chilli Red", "api_aliases": ["Red Chilli", "Red Chili", "Dry Chilli"]},
    "red_gram": {"label": "Red gram", "api_name": "Arhar (Tur/Red Gram)", "api_aliases": ["Red Gram", "Arhar", "Tur"]},
    "green_gram": {"label": "Green gram", "api_name": "Green Gram (Moong)(Whole)", "api_aliases": ["Green Gram", "Moong", "Green Gram (Moong)"]},
    "black_gram": {"label": "Black gram", "api_name": "Black Gram (Urd Beans)(Whole)", "api_aliases": ["Black Gram", "Urad", "Black Gram (Urd Beans)"]},
    "soybean": {"label": "Soybean", "api_name": "Soyabean", "api_aliases": ["Soybean"]},
    "jowar": {"label": "Jowar", "api_name": "Jowar(Sorghum)", "api_aliases": ["Jowar", "Sorghum"]},
    "bajra": {"label": "Bajra", "api_name": "Bajra(Pearl Millet/Cumbu)", "api_aliases": ["Bajra", "Pearl Millet"]},
    "castor": {"label": "Castor seed", "api_name": "Castor Seed", "api_aliases": ["Castor"]},
    "sesame": {"label": "Sesame", "api_name": "Sesamum(Sesame,Gingelly,Til)", "api_aliases": ["Sesame", "Sesamum", "Gingelly", "Til"]},
    "sunflower": {"label": "Sunflower", "api_name": "Sunflower"},
    "bengal_gram": {"label": "Bengal gram", "api_name": "Bengal Gram(Gram)(Whole)", "api_aliases": ["Bengal Gram", "Chickpea"]},
    "banana": {"label": "Banana", "api_name": "Banana"},
    "mango": {"label": "Mango", "api_name": "Mango"},
    "potato": {"label": "Potato", "api_name": "Potato"},
}

ALIASES = {
    "tomato": "tomato", "టమాటా": "tomato", "టమాట": "tomato", "टमाटर": "tomato",
    "onion": "onion", "ఉల్లిపాయ": "onion", "ఉల్లిగడ్డ": "onion", "प्याज": "onion", "प्याज़": "onion",
    "green chilli": "green_chilli", "green chili": "green_chilli", "మిర్చి": "green_chilli", "పచ్చిమిర్చి": "green_chilli", "हरी मिर्च": "green_chilli", "मिर्च": "green_chilli",
    "paddy": "paddy", "rice": "paddy", "వరి": "paddy", "धान": "paddy", "चावल": "paddy",
    "maize": "maize", "corn": "maize", "మొక్కజొన్న": "maize", "मक्का": "maize",
    "groundnut": "groundnut", "peanut": "groundnut", "వేరుశెనగ": "groundnut", "मूंगफली": "groundnut",
    "turmeric": "turmeric", "పసుపు": "turmeric", "हल्दी": "turmeric",
    "cotton": "cotton", "పత్తి": "cotton", "कपास": "cotton",
    "red chilli": "red_chilli", "red chili": "red_chilli", "chilli red": "red_chilli", "ఎర్ర మిరప": "red_chilli", "ఎండు మిరప": "red_chilli", "लाल मिर्च": "red_chilli",
    "red gram": "red_gram", "arhar": "red_gram", "tur": "red_gram", "కందులు": "red_gram", "కందిపప్పు": "red_gram", "अरहर": "red_gram", "तूर": "red_gram",
    "green gram": "green_gram", "moong": "green_gram", "పెసలు": "green_gram", "పెసర": "green_gram", "मूंग": "green_gram",
    "black gram": "black_gram", "urad": "black_gram", "మినుములు": "black_gram", "మినుము": "black_gram", "उड़द": "black_gram",
    "soybean": "soybean", "soyabean": "soybean", "సోయాబీన్": "soybean", "सोयाबीन": "soybean",
    "jowar": "jowar", "sorghum": "jowar", "జొన్న": "jowar", "జొన్నలు": "jowar", "ज्वार": "jowar",
    "bajra": "bajra", "pearl millet": "bajra", "సజ్జ": "bajra", "సజ్జలు": "bajra", "बाजरा": "bajra",
    "castor": "castor", "castor seed": "castor", "ఆముదం": "castor", "अरंडी": "castor",
    "sesame": "sesame", "sesamum": "sesame", "gingelly": "sesame", "నువ్వులు": "sesame", "తిల": "sesame", "तिल": "sesame",
    "sunflower": "sunflower", "పొద్దుతిరుగుడు": "sunflower", "సూర్యకాంతి": "sunflower", "सूरजमुखी": "sunflower",
    "bengal gram": "bengal_gram", "chickpea": "bengal_gram", "శనగలు": "bengal_gram", "శనగ": "bengal_gram", "चना": "bengal_gram",
    "banana": "banana", "అరటి": "banana", "అరటిపండు": "banana", "केला": "banana",
    "mango": "mango", "మామిడి": "mango", "आम": "mango",
    "potato": "potato", "బంగాళదుంప": "potato", "ఆలుగడ్డ": "potato", "आलू": "potato",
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
    db.execute("""CREATE TABLE IF NOT EXISTS farmers (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        phone TEXT NOT NULL UNIQUE,
        pin_salt TEXT NOT NULL,
        pin_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS farmer_sessions (
        token_hash TEXT PRIMARY KEY,
        farmer_id INTEGER NOT NULL,
        expires_at TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS farmer_auth_failures (
        id INTEGER PRIMARY KEY,
        phone TEXT NOT NULL,
        attempted_at TEXT NOT NULL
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
        "cotton": {"Medchal": 6900, "Bowenpally": 7050, "Erragadda": 6980, "Shamirpet": 6800, "Warangal": 7120, "Siddipet": 7010},
        "red_chilli": {"Medchal": 9200, "Bowenpally": 9600, "Erragadda": 9450, "Shamirpet": 9000, "Warangal": 9850, "Siddipet": 9500},
        "red_gram": {"Medchal": 6800, "Bowenpally": 6950, "Erragadda": 6900, "Shamirpet": 6700, "Warangal": 7100, "Siddipet": 7000},
        "green_gram": {"Medchal": 7200, "Bowenpally": 7400, "Erragadda": 7300, "Shamirpet": 7050, "Warangal": 7500, "Siddipet": 7350},
        "black_gram": {"Medchal": 7000, "Bowenpally": 7200, "Erragadda": 7100, "Shamirpet": 6850, "Warangal": 7300, "Siddipet": 7150},
        "soybean": {"Medchal": 4100, "Bowenpally": 4250, "Erragadda": 4180, "Shamirpet": 4000, "Warangal": 4320, "Siddipet": 4220},
        "jowar": {"Medchal": 2750, "Bowenpally": 2860, "Erragadda": 2800, "Shamirpet": 2670, "Warangal": 2920, "Siddipet": 2840},
        "bajra": {"Medchal": 2250, "Bowenpally": 2340, "Erragadda": 2290, "Shamirpet": 2180, "Warangal": 2400, "Siddipet": 2320},
        "castor": {"Medchal": 5350, "Bowenpally": 5520, "Erragadda": 5450, "Shamirpet": 5200, "Warangal": 5600, "Siddipet": 5480},
        "sesame": {"Medchal": 8900, "Bowenpally": 9200, "Erragadda": 9050, "Shamirpet": 8700, "Warangal": 9400, "Siddipet": 9180},
        "sunflower": {"Medchal": 5900, "Bowenpally": 6100, "Erragadda": 6000, "Shamirpet": 5750, "Warangal": 6250, "Siddipet": 6080},
        "bengal_gram": {"Medchal": 5200, "Bowenpally": 5350, "Erragadda": 5280, "Shamirpet": 5050, "Warangal": 5450, "Siddipet": 5320},
        "banana": {"Medchal": 1850, "Bowenpally": 1980, "Erragadda": 1920, "Shamirpet": 1780, "Warangal": 2050, "Siddipet": 1950},
        "mango": {"Medchal": 3200, "Bowenpally": 3450, "Erragadda": 3330, "Shamirpet": 3050, "Warangal": 3600, "Siddipet": 3420},
        "potato": {"Medchal": 1550, "Bowenpally": 1680, "Erragadda": 1620, "Shamirpet": 1480, "Warangal": 1750, "Siddipet": 1650},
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
        official_names = {crop["label"], crop["api_name"], *crop.get("api_aliases", [])}
        if normalized in {normalized_name(name) for name in official_names}:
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


def normalize_farmer_phone(value: Any) -> str:
    phone = re.sub(r"\D", "", str(value or ""))
    if phone.startswith("91") and len(phone) == 12:
        phone = phone[2:]
    if len(phone) != 10 or phone[0] not in "6789":
        raise HTTPException(status_code=422, detail="Enter a valid 10-digit Indian mobile number.")
    return phone


def hash_farmer_pin(pin: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, 180_000)
    return salt.hex(), derived.hex()


def create_farmer_session(db: sqlite3.Connection, farmer_id: int, request: Request, response: JSONResponse) -> None:
    now = datetime.now(timezone.utc)
    token = secrets.token_urlsafe(32)
    expires_at = (now + timedelta(days=7)).isoformat(timespec="seconds")
    db.execute("DELETE FROM farmer_sessions WHERE expires_at <= ?", (now.isoformat(timespec="seconds"),))
    db.execute(
        "INSERT INTO farmer_sessions(token_hash, farmer_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
        (hashlib.sha256(token.encode("utf-8")).hexdigest(), farmer_id, expires_at, now.isoformat(timespec="seconds")),
    )
    db.commit()
    response.set_cookie(
        "farmer_session",
        token,
        max_age=7 * 24 * 60 * 60,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
        path="/",
    )


def current_farmer(request: Request) -> dict[str, Any] | None:
    token = request.cookies.get("farmer_session")
    if not token:
        return None
    if secrets.compare_digest(token, DEMO_SESSION_TOKEN):
        return {"name": "Demo Farmer", "phone": DEMO_FARMER_PHONE, "demo": True}
    db = connect_db()
    row = db.execute(
        """SELECT farmers.id, farmers.name, farmers.phone
        FROM farmer_sessions JOIN farmers ON farmers.id = farmer_sessions.farmer_id
        WHERE farmer_sessions.token_hash = ? AND farmer_sessions.expires_at > ?""",
        (hashlib.sha256(token.encode("utf-8")).hexdigest(), datetime.now(timezone.utc).isoformat(timespec="seconds")),
    ).fetchone()
    db.close()
    return dict(row) if row else None


@app.get("/")
def index() -> RedirectResponse:
    return RedirectResponse(url="/login?next=%2Fmarket", status_code=303)


@app.get("/market")
def market(request: Request):
    if not current_farmer(request):
        return RedirectResponse(url="/login?next=%2Fmarket", status_code=303)
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/comparison")
def comparison_page(request: Request):
    if not current_farmer(request):
        destination = "/comparison"
        if request.url.query:
            destination += f"?{request.url.query}"
        login_next = urllib.parse.quote(destination, safe="")
        return RedirectResponse(url=f"/login?next={login_next}", status_code=303)
    return FileResponse(ROOT / "static" / "comparison.html")


@app.get("/login")
def login_page() -> FileResponse:
    return FileResponse(ROOT / "static" / "login.html")


@app.post("/api/auth/register")
async def register_farmer(request: Request) -> JSONResponse:
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Enter your account details and try again.")
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Enter your account details and try again.")
    name = str(payload.get("name", "")).strip()[:80]
    phone = normalize_farmer_phone(payload.get("phone"))
    pin = str(payload.get("pin", ""))
    if phone == DEMO_FARMER_PHONE:
        raise HTTPException(status_code=409, detail="This mobile number is reserved for the shared demo account.")
    if not name:
        raise HTTPException(status_code=422, detail="Enter your name.")
    if not re.fullmatch(r"[0-9]{6}", pin):
        raise HTTPException(status_code=422, detail="Choose a 6-digit PIN.")
    salt, pin_hash = hash_farmer_pin(pin)
    db = connect_db()
    try:
        cursor = db.execute(
            "INSERT INTO farmers(name, phone, pin_salt, pin_hash, created_at) VALUES (?, ?, ?, ?, ?)",
            (name, phone, salt, pin_hash, datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
    except sqlite3.IntegrityError:
        db.close()
        raise HTTPException(status_code=409, detail="An account already uses this mobile number. Sign in instead.")
    farmer_id = int(cursor.lastrowid)
    response = JSONResponse({"farmer": {"name": name, "phone": phone}}, status_code=201)
    create_farmer_session(db, farmer_id, request, response)
    db.close()
    return response


@app.post("/api/auth/login")
async def login_farmer(request: Request) -> JSONResponse:
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Enter your mobile number and PIN.")
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Enter your mobile number and PIN.")
    phone = normalize_farmer_phone(payload.get("phone"))
    pin = str(payload.get("pin", ""))
    if phone == DEMO_FARMER_PHONE and secrets.compare_digest(pin, DEMO_FARMER_PIN):
        response = JSONResponse({"farmer": {"name": "Demo Farmer", "phone": DEMO_FARMER_PHONE, "demo": True}})
        response.set_cookie(
            "farmer_session",
            DEMO_SESSION_TOKEN,
            max_age=7 * 24 * 60 * 60,
            httponly=True,
            secure=request.url.scheme == "https",
            samesite="lax",
            path="/",
        )
        return response
    db = connect_db()
    now = datetime.now(timezone.utc)
    db.execute("DELETE FROM farmer_auth_failures WHERE attempted_at <= ?", ((now - timedelta(minutes=15)).isoformat(timespec="seconds"),))
    failures = db.execute(
        "SELECT COUNT(*) AS count FROM farmer_auth_failures WHERE phone = ? AND attempted_at > ?",
        (phone, (now - timedelta(minutes=15)).isoformat(timespec="seconds")),
    ).fetchone()["count"]
    if failures >= 8:
        db.close()
        raise HTTPException(status_code=429, detail="Too many attempts. Wait 15 minutes and try again.")
    farmer = db.execute("SELECT * FROM farmers WHERE phone = ?", (phone,)).fetchone()
    valid = False
    if farmer and re.fullmatch(r"[0-9]{6}", pin):
        _, attempted_hash = hash_farmer_pin(pin, bytes.fromhex(farmer["pin_salt"]))
        valid = secrets.compare_digest(attempted_hash, farmer["pin_hash"])
    if not valid:
        db.execute(
            "INSERT INTO farmer_auth_failures(phone, attempted_at) VALUES (?, ?)",
            (phone, now.isoformat(timespec="seconds")),
        )
        db.commit()
        db.close()
        raise HTTPException(status_code=401, detail="Mobile number or PIN is incorrect.")
    db.execute("DELETE FROM farmer_auth_failures WHERE phone = ?", (phone,))
    response = JSONResponse({"farmer": {"name": farmer["name"], "phone": farmer["phone"]}})
    create_farmer_session(db, int(farmer["id"]), request, response)
    db.close()
    return response


@app.get("/api/auth/me")
def farmer_session(request: Request) -> dict[str, Any]:
    farmer = current_farmer(request)
    if not farmer:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    return {"farmer": farmer}


@app.post("/api/auth/logout")
def logout_farmer(request: Request) -> JSONResponse:
    token = request.cookies.get("farmer_session")
    if token:
        db = connect_db()
        db.execute("DELETE FROM farmer_sessions WHERE token_hash = ?", (hashlib.sha256(token.encode("utf-8")).hexdigest(),))
        db.commit()
        db.close()
    response = JSONResponse({"message": "Signed out."})
    response.delete_cookie("farmer_session", httponly=True, secure=request.url.scheme == "https", samesite="lax", path="/")
    return response


@app.get("/api/crops")
def get_crops() -> list[dict[str, str]]:
    return [{"id": key, "name": crop["label"]} for key, crop in CROPS.items()]


@app.get("/api/locations")
def get_locations() -> dict[str, Any]:
    states = sorted(GEOGRAPHY.get("states", []), key=lambda item: item["name"])
    districts = []
    for district in GEOGRAPHY.get("districts", []):
        record = {**district, "hasCoordinates": coordinates_for_district(district) is not None}
        districts.append(record)
    return {"states": states, "districts": districts, "updatedAt": GEOGRAPHY.get("updatedAt")}


@app.get("/api/villages")
def get_villages(state_code: str = Query(...), district_code: str = Query(...)) -> list[dict[str, str]]:
    district = DISTRICTS_BY_CODE.get(district_code)
    if not district or str(district["stateCode"]) != state_code:
        raise HTTPException(status_code=404, detail="Choose a valid district.")
    if state_code not in {"28", "36"}:
        return []
    return VILLAGES_BY_DISTRICT.get(district_code, [])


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
    request: Request,
    crop: str = Query(...),
    quantity: float = Query(..., gt=0, le=10000),
    location: str = Query(...),
    state_code: str | None = Query(None),
    district_code: str | None = Query(None),
    village: str | None = Query(None),
    transport_rate: float = Query(1.5, ge=0, le=100),
    latitude: float | None = Query(None, ge=-90, le=90),
    longitude: float | None = Query(None, ge=-180, le=180),
) -> dict[str, Any]:
    if not current_farmer(request):
        raise HTTPException(status_code=401, detail="Sign in to compare mandi prices.")
    crop_id = ALIASES.get(crop.strip().casefold(), crop.strip().casefold())
    if crop_id not in CROPS:
        raise HTTPException(status_code=422, detail="Choose one of the supported crops.")
    if (latitude is None) != (longitude is None):
        raise HTTPException(status_code=422, detail="Both location coordinates are required.")
    selected_state = STATES_BY_CODE.get(state_code or "")
    selected_district = DISTRICTS_BY_CODE.get(district_code or "")
    if selected_district and state_code and str(selected_district["stateCode"]) != state_code:
        raise HTTPException(status_code=422, detail="Choose a district in the selected state.")
    location_state = selected_state["name"] if selected_state else None
    place_key = location.strip()

    if latitude is not None and longitude is not None:
        if location_state and location_state not in {"Telangana", "Andhra Pradesh"}:
            raise HTTPException(
                status_code=422,
                detail="Mandi price coverage currently includes Telangana and nearby Andhra Pradesh markets only.",
            )
        place_key = "Current device location"
        place = {"lat": latitude, "lon": longitude}
    elif selected_district:
        if location_state not in {"Telangana", "Andhra Pradesh"}:
            raise HTTPException(
                status_code=422,
                detail="Mandi price coverage currently includes Telangana and nearby Andhra Pradesh markets only.",
            )
        if village:
            village_name = village.strip()
            matching_village = next(
                (item for item in VILLAGES_BY_DISTRICT.get(district_code or "", [])
                 if normalize_location_name(item["name"]) == normalize_location_name(village_name)),
                None,
            )
            if not matching_village:
                raise HTTPException(status_code=422, detail="Choose a village from the selected district's suggestions.")
            place_key = matching_village["name"]
        else:
            place_key = selected_district["name"]
        place = coordinates_for_district(selected_district)
        if not place:
            raise HTTPException(
                status_code=422,
                detail="A district-centre point is not available for this area. Use my location for a distance estimate.",
            )
    else:
        place_input = location.strip().casefold()
        place_key = next((key for key in LOCATIONS if key.casefold() == place_input), None)
        place_key = place_key or LOCATION_ALIASES.get(place_input)
        if not place_key:
            raise HTTPException(status_code=422, detail={"message": "Choose a supported village or district centre.", "locations": list(LOCATIONS)})
        place = LOCATIONS[place_key]
        location_state = place.get("state")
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
            "_distance_exact_km": road_distance,
        })
    # Pick the five nearest markets that have a price for this crop, then rank
    # those options by net return. Keep exact distance for selection and ties.
    items.sort(key=lambda item: item["_distance_exact_km"])
    items = items[:NEARBY_MANDI_LIMIT]
    items.sort(key=lambda item: (item["net_total"], -item["_distance_exact_km"]), reverse=True)
    for item in items:
        item.pop("_distance_exact_km", None)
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
        "distance_method": "Estimated road distance from device coordinates (straight-line distance × 1.25)" if latitude is not None else "Estimated road distance from district centre (straight-line distance × 1.25)",
        "source": source,
        "data_as_of": max(item["price_date"] for item in items),
        "signal": {"code": signal_code, "text": signal, "market": best["mandi"]},
        "recommendations": items,
    }

