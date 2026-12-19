<img src="frontend/public/palm.svg" alt="" width="72">

# Liwa Farm Assistant

Daily, weather-based water advice for small date farms in Liwa (Al Dhafra, Abu Dhabi).
The aim is to **stop over-watering**: bring farms back to the safe, research-backed amount, step by step.
Built for the Tatweer Hackathon Edition 2 (Environment track).

- **Live app:** https://tatweer-dusky.vercel.app
- **Demo farm:** https://tatweer-dusky.vercel.app/f/demo-liwa (in Arabic: add `?lang=ar`)

The API runs on Render's free plan and sleeps when nobody uses it, so the first page can take about 50 seconds to load.

![Home page](docs/screenshots/home-desktop.png)

## What it does

- **Today's water:** litres per palm (and pump minutes) from today's weather, the farm's details and the salt in its water. It cuts at most 15% a week from the farm's usual amount and never goes below a safe minimum.
- **Salt check:** a weekly salinity reading. Farms with an RO unit get the share of RO water to mix in, and a warning when the well gets saltier.
- **Done:** the farmer records what they actually gave. **Results** shows litres saved, savings in dirhams (if the pumping cost is given), RO hours and brine avoided.
- **Frond pickup:** the farmer asks for cut palm fronds to be collected; the team confirms the day on the team page.
- **Are my dates ripe?** A photo check that picks a ripeness stage (needs a free AI key, see below), plus a colour guide that always works.
- **Map:** tap or drag a pin to set the farm's location.
- **Share and listen:** send today's advice to WhatsApp, or have the phone read it aloud.
- **Privacy:** consent at sign-up, and a **My data** page to correct, download or delete everything.
- **English and Arabic**, on phones, tablets and computers.
- **Team page:** all farms, pickup requests, and a CSV export with names replaced by codes.

## Screenshots

| Today | Today (Arabic) | Salt check (Arabic) | Results | Dates |
|---|---|---|---|---|
| ![Today](docs/screenshots/today-en.png) | ![Today in Arabic](docs/screenshots/today-ar.png) | ![Salt check in Arabic](docs/screenshots/salinity-ar.png) | ![Results](docs/screenshots/results-en.png) | ![Date ripeness guide](docs/screenshots/dates-en.png) |

On Today, the water under the palm shows today's advice. The dashed line is the farm's usual amount.

## Built with

| Part | Tools |
|---|---|
| Web app | React, TypeScript, Vite, Tailwind CSS, on Vercel |
| API | Python, FastAPI, SQLModel, on Render |
| Database | Postgres on Supabase (SQLite on your computer) |
| Weather | [Open-Meteo](https://open-meteo.com) |
| Map | [OpenStreetMap](https://www.openstreetmap.org/copyright) |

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
| "The photo check did not work" | The AI service was busy or the key is wrong. The API terminal shows a line starting `Gemini API error` or `Groq API error` with the reason. Error 503 means busy: try again in a few minutes. |
| "Our server had a problem" after a `git pull` | The database may have changed. Reset it as described in the next row. |
| Want to start with an empty database | Stop the API, delete `backend/liwa.db`, and run the `app.seed` command again. This deletes every farm on your computer. |

## Project layout

```
backend/app/advice/       formulas and every constant (config.py)
backend/app/              API, database, weather, demo seed
backend/tests/            tests
frontend/src/pages/       one file per screen
frontend/src/components/  shared parts, icons and illustrations
frontend/src/locales/     English and Arabic text
docs/                     formulas, decisions, privacy, screenshots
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

GitHub runs the same checks on every pull request and every push to `main`, with the API tests on both SQLite and Postgres.

## API endpoints

| Method | Path | What |
|---|---|---|
| GET | `/api/health` | Whether the API is running |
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
| GET | `/api/farms/{token}/results` | Litres and dirhams saved, days logged, RO hours, brine avoided |
| GET | `/api/admin/farms` | Team list (header `X-Admin-Password`) |
| GET | `/api/admin/export.csv` | CSV export, names replaced by codes (`?anonymize=false` keeps farm names) |

## Deploy (free tiers)

Do these in order. Each takes about 5 minutes.

When you paste values into Render or Vercel, don't press Enter after them. The API ignores stray spaces and line breaks, but the web app's settings don't.

**1. Database (Supabase)**
1. Create a project at supabase.com. Save the database password. Use letters and numbers only: symbols such as `@`, `#`, `/` or `%` break the connection string.
2. Click **Connect**, then copy the **Session pooler** connection string. Don't use "Direct connection": it's IPv6 only, and Render can't reach it. It looks like
   `postgresql://postgres.xxxx:[PASSWORD]@aws-0-<region>.pooler.supabase.com:5432/postgres`.
   Put your password in place of `[PASSWORD]`.
3. Tables and the demo farm are created automatically when the API starts.

**2. API (Render)**
1. Push this repo to GitHub.
2. render.com: **New → Blueprint**, then pick the repo. Render reads `render.yaml`.
3. Fill in the env vars:
   - `DATABASE_URL`: the Supabase string from step 1
   - `ADMIN_PASSWORD`: at least 12 characters, or the team page stays off. Share it with the team only
   - `GEMINI_API_KEY`: optional, free, turns on the photo ripeness check (see above for how to get one)
   - `GROQ_API_KEY`: optional, free, tried when Gemini is busy. Setting both is best: Gemini's free model often answers "high demand"
   - To change a model without a code change, add `GEMINI_MODEL` or `GROQ_MODEL` (see [backend/.env.example](backend/.env.example))
   - `ANTHROPIC_API_KEY`: optional, paid, tried last. Leave empty if you don't have one.
   - `WEATHER_BACKUP_URL`: already filled in from `render.yaml`. If your site has another address, change it to that address plus `/weather`
   - `FRONTEND_ORIGINS`: your Vercel URL from step 3. Put `https://example.com` for now and change it after step 3
4. When it's live, open `https://<your-api>.onrender.com/api/health`. It should show `{"ok":true}`.
   Note: on the free plan the API sleeps after 15 minutes idle, and the first request then takes about 50 seconds. Open the link yourself a minute before a demo or tester session.

**3. Web app (Vercel)**
1. vercel.com: **Add New → Project**, then click **Import** next to the repo. Don't use the **Deploy** box at the top, which skips the settings.
2. Vercel finds two apps and offers a "Services" setup without a Deploy button. On the **frontend** row, click **Import single project**. Check that **Root Directory** is `frontend` and the preset is **Vite**. (The backend runs on Render, not Vercel.)
3. Add the env vars **before** you deploy. The web app reads them while it builds; if you change them later, use **Deployments → ⋯ → Redeploy**.
   - `VITE_API_URL`: `https://<your-api>.onrender.com` (no trailing slash)
   - `VITE_PRIVACY_CONTACT`: the email address shown on the privacy page
4. Deploy. Copy the site address from **Domains**, then go back to Render and set `FRONTEND_ORIGINS` to it with `https://` in front and no `/` at the end, e.g. `https://tatweer-dusky.vercel.app`.

**4. Check**
- `https://<your-app>.vercel.app/f/demo-liwa` shows the demo farm.
- Register a test farm, press **Done**, add a salt reading, and look at **Results**.
- Book a frond pickup, then open `/team`, enter the password, confirm the pickup and export the CSV.
- On **Dates**, upload a photo of dates.
- Rate limits count each visitor separately through the `cf-connecting-ip` header. Enter a wrong team password 6 times on Wi-Fi, then check that a phone on mobile data can still sign in.

**If something doesn't work online**

| Problem | Fix |
|---|---|
| Render deploy fails with `database "postgres" does not exist` | The `DATABASE_URL` value had a line break at the end. The API now removes it; redeploy. |
| Render deploy fails with `password authentication failed` | Wrong password in `DATABASE_URL`, or `[PASSWORD]` and its brackets weren't replaced. |
| Every page in the app says it can't reach the server | `VITE_API_URL` (Vercel) or `FRONTEND_ORIGINS` (Render) doesn't match the real address. Fix it; after changing `VITE_API_URL`, redeploy on Vercel. |
| Team page is turned off | `ADMIN_PASSWORD` on Render is shorter than 12 characters. |
| "The photo check did not work" | Render → **Logs**: look for `Gemini API error` or `Groq API error`. 503 = busy, try later or add the other key; 429 = free daily limit used; 400 or 401 = wrong key; 404 = the model was renamed, set `GEMINI_MODEL` or `GROQ_MODEL`. |
| Today's page says "Weather service is down" | Render → **Logs**: look for `weather service error`. Check that `WEATHER_BACKUP_URL` on Render is your site address plus `/weather`. |
| Map shows "Access blocked" | Reload the page after the latest deploy. The map must send the site address to OpenStreetMap, which the current code does. |

## Docs

- [docs/demo.mp4](docs/demo.mp4): demo video, under a minute
- [docs/pitch-deck.pdf](docs/pitch-deck.pdf): pitch deck, 8 slides
- [docs/COMPARISON.md](docs/COMPARISON.md): what already exists and how this app differs
- [docs/FORMULAS.md](docs/FORMULAS.md): every formula, its source, and every value still marked VERIFY
- [docs/DECISIONS.md](docs/DECISIONS.md): choices we made where the brief was unclear
- [docs/PRIVACY.md](docs/PRIVACY.md): personal data, security, and what to do before real farmers use it

## Team

CODEV - Alpha

- Abdul Bari Mohammed (team leader)
- Umair Raizan
- Sajid Ali
- Sadi Alhayek
- Keval Doshi

## AI tools used

- **Claude Code (Anthropic):** helped write, test and review the code and documentation, and draw the logo and illustrations.

In the app, AI is used only for the optional date photo check (Google Gemini, Groq or Anthropic Claude), which picks a ripeness stage from a fixed list. The water advice uses no AI: it comes from the fixed formulas in [docs/FORMULAS.md](docs/FORMULAS.md).

## Licence

[MIT](LICENSE), © 2026 CODEV - Alpha.

The fonts, El Messiri and Readex Pro, are under the SIL Open Font License.
