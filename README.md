# Liwa Farm Assistant

Daily, weather-based water advice for small date farms in Liwa (Al Dhafra, Abu Dhabi).
The aim is to **stop over-watering**: bring farms back to the safe, research-backed amount, step by step.
Built for the Tatweer Hackathon Edition 2 (Environment track).

**Live app:** not online yet. To run it on your computer, see [Quick start](#quick-start).

## Screenshots

| Today (English) | Today (Arabic) | Salt check (Arabic) | Results |
|---|---|---|---|
| ![Today](docs/screenshots/today-en.png) | ![Today Arabic](docs/screenshots/today-ar.png) | ![Salinity](docs/screenshots/salinity-ar.png) | ![Results](docs/screenshots/results-en.png) |

Sign-up form: [docs/screenshots/signup-en.png](docs/screenshots/signup-en.png)

## Quick start

The app has two parts, the **API** (`backend/`) and the **web app** (`frontend/`). Each runs in its own terminal, and both must stay open.

### 1. Install these first

- [Git](https://git-scm.com/downloads)
- [Python](https://www.python.org/downloads/) 3.11 or newer. On Windows, tick **Add python.exe to PATH** in the installer.
- [Node.js](https://nodejs.org/) 20, or 22 or newer

You don't need a database or any API keys. The app creates a local SQLite file by itself. You do need internet for live weather.

### 2. Get the code

```bash
git clone https://github.com/umairai21/Tatweer.git
cd Tatweer
```

### 3. Terminal 1: start the API

**Windows** (PowerShell or Git Bash, not Command Prompt):

```bash
cd backend
python -m venv .venv
cp .env.example .env
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m app.seed
.venv/Scripts/python -m uvicorn app.main:app --reload
```

**macOS / Linux:**

```bash
cd backend
python3 -m venv .venv
cp .env.example .env
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m app.seed
.venv/bin/python -m uvicorn app.main:app --reload
```

It's ready when you see `Application startup complete`. Leave this terminal open.

### 4. Terminal 2: start the web app

Open a second terminal in the `Tatweer` folder. The commands are the same on every system:

```bash
cd frontend
npm install
npm run dev
```

### 5. Open the app

Go to **http://localhost:5173**.

| Page | Link |
|---|---|
| Demo farm with 3 weeks of made-up history | http://localhost:5173/f/demo-liwa |
| Demo farm in Arabic | http://localhost:5173/f/demo-liwa?lang=ar |
| Register a farm | http://localhost:5173/signup |
| Privacy notice | http://localhost:5173/privacy |
| Team page (password: `change-me`) | http://localhost:5173/team |
| API docs | http://localhost:8000/docs |

The team password is `ADMIN_PASSWORD` in `backend/.env`. Restart the API after changing it.

### Optional: turn on the photo ripeness check

Without this, the Dates page shows only the colour guide. To check photos you need one AI key:

- **Google Gemini (free):** sign in at [aistudio.google.com/apikey](https://aistudio.google.com/apikey) with a Google account and click **Create API key**. No card needed. The free tier has daily limits, and Google may use what you send to improve its products.
- **Groq (free):** sign in at [console.groq.com/keys](https://console.groq.com/keys) and click **Create API Key**. No card needed. Good as a second key, because the app tries it when Gemini is busy.
- **Anthropic Claude (paid):** a key from [platform.claude.com](https://platform.claude.com). Each photo is billed to that account.

In `backend/.env`, remove the `#` before `GEMINI_API_KEY=` (and/or `GROQ_API_KEY=` or `ANTHROPIC_API_KEY=`), add your key after the `=`, and restart the API. With several keys, the app tries Gemini, then Groq, then Claude until one answers. Never commit the key.

### Next time

Press `Ctrl+C` in each terminal to stop. To start again, you only need the last command from each part:

- **API**, in `backend`: `.venv/Scripts/python -m uvicorn app.main:app --reload` (macOS / Linux: `.venv/bin/python ...`)
- **Web app**, in `frontend`: `npm run dev`

After a `git pull`, run the `pip install` and `npm install` commands again in case something was added.

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognized, or opens the Microsoft Store | Install Python with **Add python.exe to PATH** ticked, then open a new terminal. |
| `No module named ...` | Use the `.venv` Python shown above, not plain `python`, and run the `pip install` command again. |
| "Can't reach the server" in the app | The API isn't running. Check terminal 1, then open http://localhost:8000/api/health. It should show `{"ok":true}`. |
| Still "Can't reach the server", but the API is running | Open the app on exactly `http://localhost:5173`. If Vite picked another port such as 5174, close whatever is using 5173 and run `npm run dev` again. |
| Port 8000 is already in use | Stop the other program that is using it (often an API you left running), then start again. |
| "This farm link is not valid" on the demo farm | Run the `app.seed` command again. It creates or resets the demo farm. |
| Team page is turned off | Check that `backend/.env` exists and `ADMIN_PASSWORD` is not empty, then restart the API. |
| "Our server had a problem" after a `git pull` | The database may have changed. Reset it as described in the next row. |
| Want to start with an empty database | Stop the API, delete `backend/liwa.db`, and run the `app.seed` command again. This deletes every farm on your computer. |

## Project layout

```
backend/app/advice/     formulas and every constant (config.py)
backend/app/            API, database, weather, demo seed
backend/tests/          tests
frontend/src/pages/     one file per screen
frontend/src/locales/   English and Arabic text
docs/                   formulas, decisions, privacy, screenshots
```

## Run the tests

macOS / Linux: use `.venv/bin/python` instead.

```bash
cd backend
.venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python -m pytest
```

```bash
cd frontend
npm run build         # type-check and build
npm run check:i18n    # English and Arabic have the same keys
```

GitHub runs the same checks on every pull request, on SQLite and Postgres.

## API endpoints

| Method | Path | What |
|---|---|---|
| POST | `/api/farms` | Sign up a farm (consent required). Returns its private token. |
| GET | `/api/farms/{token}` | Farm profile |
| PATCH | `/api/farms/{token}` | Correct contact details and location |
| PUT | `/api/farms/{token}/pump-cost` | Usual monthly pumping cost, for savings in dirhams |
| DELETE | `/api/farms/{token}` | Withdraw consent: delete the farm and all its records |
| GET | `/api/farms/{token}/export` | Copy of everything stored about the farm |
| GET | `/api/farms/{token}/today` | Today's advice |
| POST | `/api/farms/{token}/logs` | "Done": litres or minutes actually applied |
| POST / GET | `/api/farms/{token}/pickups` | Ask for frond pickup / list requests |
| POST | `/api/farms/{token}/pickups/{id}/cancel` | Cancel an open request |
| POST | `/api/farms/{token}/ripeness` | Check a date photo (needs `GEMINI_API_KEY`, `GROQ_API_KEY` or `ANTHROPIC_API_KEY`) |
| GET | `/api/ripeness/status` | Whether the photo check is turned on |
| GET / PATCH | `/api/admin/pickups` | Team: list requests / confirm, collect or cancel (`/{id}`) |
| POST / GET | `/api/farms/{token}/readings` | Weekly salinity reading / history + warning |
| GET | `/api/farms/{token}/results` | Litres saved, days logged, RO hours, brine avoided |
| GET | `/api/admin/farms` | Team list (header `X-Admin-Password`) |
| GET | `/api/admin/export.csv` | CSV export, names replaced by codes |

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
   - `ADMIN_PASSWORD`: at least 12 characters, or the team page stays off. Share it with the team only
   - `GEMINI_API_KEY`: optional, free, turns on the photo ripeness check (see above for how to get one)
   - `GROQ_API_KEY`: optional, free, tried when Gemini is busy
   - `ANTHROPIC_API_KEY`: optional, paid, tried last. Leave empty if you don't have one.
   - `FRONTEND_ORIGINS`: your Vercel URL from step 3 (you can update it after step 3)
4. When it's live, open `https://<your-api>.onrender.com/api/health`. It should show `{"ok":true}`.
   Note: on the free plan the API sleeps after 15 minutes idle, and the first request then takes about 50 seconds. Open the link yourself a minute before a demo or tester session.

**3. Web app (Vercel)**
1. vercel.com: **Add New → Project**, then import the repo.
2. Set **Root Directory** to `frontend`. Vercel detects Vite.
3. Add the env vars:
   - `VITE_API_URL`: `https://<your-api>.onrender.com` (no trailing slash)
   - `VITE_PRIVACY_CONTACT`: the email address shown on the privacy page
4. Deploy. Then go back to Render and set `FRONTEND_ORIGINS` to the Vercel URL, e.g. `https://liwa-farm.vercel.app`.

**4. Check**
- `https://<your-app>.vercel.app/f/demo-liwa` shows the demo farm.
- Register a test farm, press **Done**, add a salt reading, and look at **Results**.
- Open `/team`, enter the password and export the CSV.
- Rate limits count each visitor separately through the `cf-connecting-ip` header. Enter a wrong team password 6 times on Wi-Fi, then check that a phone on mobile data can still sign in.

## Docs

- [docs/FORMULAS.md](docs/FORMULAS.md): every formula, its source, and every value still marked VERIFY
- [docs/DECISIONS.md](docs/DECISIONS.md): choices we made where the brief was unclear
- [docs/PRIVACY.md](docs/PRIVACY.md): personal data, security, and what to do before real farmers use it

## Team

CODEV - Alpha

- Abdul Bari Mohammed Abdul Kaleem (team leader)
- Umair Raizan
- Sajid Ali
- Sadi Alhayek
- Keval Doshi

## AI tools used

- **Claude Code (Anthropic):** helped write, test and review the code and documentation.

In the app, AI is used only for the optional date photo check (Google Gemini, Groq or Anthropic Claude), which picks a ripeness stage from a fixed list. The water advice uses no AI: it comes from the fixed formulas in [docs/FORMULAS.md](docs/FORMULAS.md).

## Licence

© 2026 CODEV - Alpha. All rights reserved.
