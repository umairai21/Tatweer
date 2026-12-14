# Liwa Farm Assistant

Daily, weather-based water advice for small date farms in Liwa (Al Dhafra, Abu Dhabi).
The aim is to **stop over-watering**: bring farms back to the safe, research-backed amount, step by step.
Built for the Tatweer Hackathon Edition 2 (Environment track).

## Status

- [x] Step 1: advice logic and unit tests (`backend/app/advice/`)
- [x] Step 2: Open-Meteo fetch, caching and fallback (`backend/app/weather.py`)
- [x] Step 3: database and API (`backend/app/main.py`)
- [ ] Step 4: sign-up, Today and Done screens
- [ ] Step 5: Arabic and RTL
- [ ] Step 6: salinity, results and team pages
- [ ] Step 7: deploy

## Run the tests

```bash
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt   # Windows
# source .venv/bin/activate && pip install -r requirements-dev.txt   # macOS/Linux
python -m pytest
```

Try a live weather fetch and demo advice (Liwa by default):

```bash
cd backend
.venv/Scripts/python -m app.weather            # or: -m app.weather <lat> <lon>
```

## Run the API locally

```bash
cd backend
cp .env.example .env                 # set ADMIN_PASSWORD to use the team endpoints
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m app.seed     # demo farm, token: demo-liwa
.venv/Scripts/python -m uvicorn app.main:app --reload
```

Interactive API docs: http://localhost:8000/docs

| Method | Path | What |
|---|---|---|
| POST | `/api/farms` | Sign up a farm (consent required). Returns its private token. |
| GET | `/api/farms/{token}` | Farm profile |
| GET | `/api/farms/{token}/today` | Today's advice |
| POST | `/api/farms/{token}/logs` | "Done": litres or minutes actually applied |
| POST / GET | `/api/farms/{token}/readings` | Weekly salinity reading / history + warning |
| GET | `/api/farms/{token}/results` | Litres saved, days logged, RO hours, brine avoided |
| GET | `/api/admin/farms` | Team list (header `X-Admin-Password`) |
| GET | `/api/admin/export.csv` | CSV export, names replaced by codes |

## Docs

- [docs/FORMULAS.md](docs/FORMULAS.md): every formula, its source, and every value still marked VERIFY
- [docs/DECISIONS.md](docs/DECISIONS.md): choices we made where the brief was unclear
