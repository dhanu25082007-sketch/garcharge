import math
import sqlite3
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "gharcharge.db"
FRONTEND_INDEX = BASE_DIR.parent / "frontend" / "index.html"

app = FastAPI(title="GharCharge API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StationCreate(BaseModel):
    title: str
    host_name: str
    address: str
    latitude: float
    longitude: float
    power_phase: Literal["single_phase", "three_phase"]
    max_kw: float
    price_per_kwh: float
    has_rest_area: bool = False
    stay_fee_per_hr: float = 0.0


class BookingCreate(BaseModel):
    station_id: int
    driver_name: str
    vehicle_type: Literal["2W", "3W", "4W"]
    kwh_needed: float
    include_rest_area: bool = False


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS stations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                host_name TEXT NOT NULL,
                address TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                power_phase TEXT NOT NULL,
                max_kw REAL NOT NULL,
                price_per_kwh REAL NOT NULL,
                has_rest_area INTEGER NOT NULL DEFAULT 0,
                stay_fee_per_hr REAL NOT NULL DEFAULT 0.0,
                is_available INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                station_id INTEGER NOT NULL,
                station_title TEXT NOT NULL,
                driver_name TEXT NOT NULL,
                vehicle_type TEXT NOT NULL,
                kwh_needed REAL NOT NULL,
                estimated_hours REAL NOT NULL,
                charging_cost REAL NOT NULL,
                stay_cost REAL NOT NULL,
                total_cost REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'confirmed',
                FOREIGN KEY (station_id) REFERENCES stations (id)
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM stations").fetchone()[0]
        if count == 0:
            seed_stations = [
                (
                    "Ramesh Home Charger & Tea Stop",
                    "Ramesh Gowda",
                    "NH-44 Highway Service Road, Attibele",
                    12.7785,
                    77.7706,
                    "single_phase",
                    3.3,
                    9.0,
                    1,
                    50.0,
                    1,
                ),
                (
                    "Lakshmi Villa Fast AC Point",
                    "Lakshmi Nair",
                    "Electronic City Phase 2 Main Rd",
                    12.8452,
                    77.6602,
                    "single_phase",
                    7.4,
                    12.0,
                    0,
                    0.0,
                    1,
                ),
                (
                    "Highway 3-Phase Express Homestay",
                    "Suresh Reddy",
                    "Hosur Highway, Chandapura",
                    12.8010,
                    77.7040,
                    "three_phase",
                    22.0,
                    15.0,
                    1,
                    120.0,
                    1,
                ),
            ]
            conn.executemany(
                """
                INSERT INTO stations (
                    title, host_name, address, latitude, longitude,
                    power_phase, max_kw, price_per_kwh, has_rest_area,
                    stay_fee_per_hr, is_available
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                seed_stations,
            )


init_db()


def row_to_station(row: sqlite3.Row) -> dict:
    data = dict(row)
    data["has_rest_area"] = bool(data["has_rest_area"])
    data["is_available"] = bool(data["is_available"])
    return data


def calculate_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_radius_km = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(earth_radius_km * c, 2)


@app.get("/")
def serve_frontend():
    return FileResponse(FRONTEND_INDEX)


@app.get("/health")
def health_check():
    return {"app": "GharCharge", "status": "running", "database": "sqlite"}


@app.get("/stations/nearby")
def get_nearby_stations(
    lat: float = Query(12.8000),
    lon: float = Query(77.7100),
    radius_km: float = Query(25.0),
    sort_by: Literal["nearest", "cheapest", "fastest"] = Query("nearest"),
):
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM stations WHERE is_available = 1").fetchall()

    results = []
    for row in rows:
        station = row_to_station(row)
        dist = calculate_distance_km(lat, lon, station["latitude"], station["longitude"])
        if dist <= radius_km:
            station["distance_km"] = dist
            results.append(station)

    if sort_by == "cheapest":
        results.sort(key=lambda x: x["price_per_kwh"])
    elif sort_by == "fastest":
        results.sort(key=lambda x: x["max_kw"], reverse=True)
    else:
        results.sort(key=lambda x: x["distance_km"])

    return {"count": len(results), "stations": results}


@app.post("/stations")
def add_station(station: StationCreate):
    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO stations (
                title, host_name, address, latitude, longitude,
                power_phase, max_kw, price_per_kwh, has_rest_area,
                stay_fee_per_hr, is_available
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                station.title,
                station.host_name,
                station.address,
                station.latitude,
                station.longitude,
                station.power_phase,
                station.max_kw,
                station.price_per_kwh,
                int(station.has_rest_area),
                station.stay_fee_per_hr,
            ),
        )
        new_row = conn.execute(
            "SELECT * FROM stations WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()

    return {"message": "Station added successfully", "station": row_to_station(new_row)}


@app.post("/bookings")
def create_booking(booking: BookingCreate):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM stations WHERE id = ?", (booking.station_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Station not found")

        station = row_to_station(row)
        est_hours = round(booking.kwh_needed / station["max_kw"], 2)
        charging_cost = round(booking.kwh_needed * station["price_per_kwh"], 2)
        stay_cost = (
            round(est_hours * station["stay_fee_per_hr"], 2)
            if booking.include_rest_area and station["has_rest_area"]
            else 0.0
        )
        total_cost = round(charging_cost + stay_cost, 2)

        cursor = conn.execute(
            """
            INSERT INTO bookings (
                station_id, station_title, driver_name, vehicle_type,
                kwh_needed, estimated_hours, charging_cost, stay_cost,
                total_cost, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'confirmed')
            """,
            (
                station["id"],
                station["title"],
                booking.driver_name,
                booking.vehicle_type,
                booking.kwh_needed,
                est_hours,
                charging_cost,
                stay_cost,
                total_cost,
            ),
        )
        new_booking = dict(
            conn.execute(
                "SELECT * FROM bookings WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        )

    return {"message": "Slot booked successfully", "booking": new_booking}


@app.get("/bookings")
def list_bookings():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM bookings ORDER BY id DESC").fetchall()
    bookings = [dict(row) for row in rows]
    return {"count": len(bookings), "bookings": bookings}

