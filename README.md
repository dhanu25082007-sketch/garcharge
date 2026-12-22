# ⚡ GharCharge — Peer-to-Peer EV Charging Network

**Live Demo:** [https://garcharge.onrender.com](https://garcharge.onrender.com)

GharCharge is a full-stack peer-to-peer (P2P) electric vehicle charging marketplace that connects EV drivers in rural areas and along highways with residential power hosts. Drivers can discover nearby home chargers on an interactive map, filter by speed or price, calculate total charging + rest-stop bills in real time, and book slots—while homeowners can onboard their 1-phase or 3-phase chargers in seconds.

## Key Features
- **Interactive Map & Geospatial Sorting:** Displays nearby home chargers using Leaflet.js and Esri map tiles, calculating distances via the Haversine formula.
- **Smart Filtering:** Sort stations by **Nearest**, **Cheapest (₹/kWh)**, or **Fastest (3-Phase / kW)**.
- **Live Bill & Time Calculator:** Automatically computes estimated charging duration, energy cost, and optional rest-stop/accommodation fees before booking.
- **Host Onboarding:** Homeowners can list new chargers (1-Phase 230V or 3-Phase 415V) and publish them live to the map.
- **Persistent Storage:** All stations and confirmed bookings are stored in SQLite.

## Tech Stack
- **Backend:** Python, FastAPI, Uvicorn, Pydantic
- **Database:** SQLite
- **Frontend:** HTML5, Tailwind CSS, JavaScript, Leaflet.js (Esri World Street Map)
- **Deployment:** Render (Web Service)

## API Endpoints
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the interactive web frontend |
| `GET` | `/health` | Health check endpoint |
| `GET` | `/stations/nearby` | Returns available chargers sorted by `nearest`, `cheapest`, or `fastest` |
| `POST` | `/stations` | Registers a new residential EV charging station |
| `POST` | `/bookings` | Creates a booking and calculates total charging + rest-stop cost |
| `GET` | `/bookings` | Lists all confirmed bookings |

## Run Locally
```bash
git clone [https://github.com/dhanu25082007-sketch/garcharge.git](https://github.com/dhanu25082007-sketch/garcharge.git)
cd garcharge/backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
