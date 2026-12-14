# Liwa Farm Assistant

Daily, weather-based water advice for small date farms in Liwa (Al Dhafra, Abu Dhabi).
The aim is to **stop over-watering**: bring farms back to the safe, research-backed amount, step by step.
Built for the Tatweer Hackathon Edition 2 (Environment track).

## Status

- [x] Step 1: advice logic and unit tests (`backend/app/advice/`)
- [ ] Step 2: Open-Meteo fetch, caching and fallback
- [ ] Step 3: database and API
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

## Docs

- [docs/FORMULAS.md](docs/FORMULAS.md): every formula, its source, and every value still marked VERIFY
- [docs/DECISIONS.md](docs/DECISIONS.md): choices we made where the brief was unclear
