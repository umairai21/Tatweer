# Liwa Farm Assistant

Daily, weather-based water advice for small date farms in Liwa (Al Dhafra, Abu Dhabi).
The aim is to **stop over-watering**: bring farms back to the safe, research-backed amount, step by step.
Built for the Tatweer Hackathon Edition 2 (Environment track).

## Screenshots

| Today (English) | Today (Arabic) | Salt check (Arabic) | Results |
|---|---|---|---|
| ![Today](docs/screenshots/today-en.png) | ![Today Arabic](docs/screenshots/today-ar.png) | ![Salinity](docs/screenshots/salinity-ar.png) | ![Results](docs/screenshots/results-en.png) |

Sign-up form: [docs/screenshots/signup-en.png](docs/screenshots/signup-en.png)

## Status

- [x] Step 1: advice logic and unit tests (`backend/app/advice/`)
- [x] Step 2: Open-Meteo fetch, caching and fallback (`backend/app/weather.py`)
- [x] Step 3: database and API (`backend/app/main.py`)
- [x] Step 4: sign-up, Today and Done screens (`frontend/`)
- [x] Step 5: Arabic and RTL (`frontend/src/locales/`)
- [x] Step 6: salinity, results and team pages
- [x] Step 7: deploy config (`render.yaml`, `frontend/vercel.json`): see **Deploy** below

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

## Run the web app locally

With the API running (above), in a second terminal:

```bash
cd frontend
npm install
npm run dev            # http://localhost:5173
```

- Demo farm: http://localhost:5173/f/demo-liwa (add `?lang=ar` for Arabic)
- Register a farm: http://localhost:5173/signup
- Team page: http://localhost:5173/team (password = `ADMIN_PASSWORD` in `backend/.env`)

Checks: `npm run build` (type-check and build) and `npm run check:i18n` (English and Arabic have the same keys).

## Deploy (free tiers)

Do these in order. Each takes about 5 minutes.

**1. Database (Supabase)**
1. Create a project at supabase.com. Save the database password.
2. Click **Connect**, then copy the **Session pooler** connection string. Don't use "Direct connection": it's IPv6 only, and Render can't reach it. It looks like
   `postgresql://postgres.xxxx:[PASSWORD]@aws-0-<region>.pooler.supabase.com:5432/postgres`.
   Put your password in place of `[PASSWORD]`.
3. Tables are created automatically when the API starts.

**2. API (Render)**
1. Push this repo to GitHub.
2. render.com: **New → Blueprint**, then pick the repo. Render reads `render.yaml`.
3. Fill in the env vars:
   - `DATABASE_URL`: the Supabase string from step 1
   - `ADMIN_PASSWORD`: pick one and share it with the team only
   - `FRONTEND_ORIGINS`: your Vercel URL from step 3 (you can update it after step 3)
4. When it's live, open `https://<your-api>.onrender.com/api/health`. It should show `{"ok":true}`.
   Note: on the free plan the API sleeps after 15 minutes idle, and the first request then takes about 50 seconds. Open the link yourself a minute before a demo or tester session.

**3. Web app (Vercel)**
1. vercel.com: **Add New → Project**, then import the repo.
2. Set **Root Directory** to `frontend`. Vercel detects Vite.
3. Add the env var `VITE_API_URL` = `https://<your-api>.onrender.com` (no trailing slash).
4. Deploy. Then go back to Render and set `FRONTEND_ORIGINS` to the Vercel URL, e.g. `https://liwa-farm.vercel.app`.

**4. Check**
- `https://<your-app>.vercel.app/f/demo-liwa` shows the demo farm.
- Register a test farm, press **Done**, add a salt reading, and look at **Results**.
- Open `/team`, enter the password and export the CSV.

## Docs

- [docs/FORMULAS.md](docs/FORMULAS.md): every formula, its source, and every value still marked VERIFY
- [docs/DECISIONS.md](docs/DECISIONS.md): choices we made where the brief was unclear
