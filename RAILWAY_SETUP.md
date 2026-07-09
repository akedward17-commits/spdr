# Railway Setup Guide

Step-by-step instructions for deploying SPDR to [Railway](https://railway.app).

---

## Overview

SPDR is a monorepo with two services:

| Service | Directory | Framework |
|---------|-----------|-----------|
| Backend | `backend/` | Python / FastAPI |
| Frontend | `frontend/` | Next.js |

Both services are deployed as separate Railway services within the same project, sharing a PostgreSQL database plugin.

---

## Prerequisites

- A [Railway account](https://railway.app) (free tier available)
- Your code pushed to a GitHub repository
- Railway CLI installed (optional but useful): `npm install -g @railway/cli`

---

## Step 1 — Create a Railway Project

1. Go to [railway.app/dashboard](https://railway.app/dashboard) and click **New Project**.
2. Select **Deploy from GitHub repo** and authorise Railway to access your repository.
3. Railway will create a project. You will add services to it in the next steps.

---

## Step 2 — Add a PostgreSQL Database

1. Inside your project, click **New** → **Database** → **Add PostgreSQL**.
2. Railway provisions a PostgreSQL instance and automatically makes `DATABASE_URL` available to all services in the project as a shared variable.
3. No further configuration is needed — the backend reads `DATABASE_URL` at startup and converts it to the `asyncpg` format automatically.

> **Note:** If you prefer to start with SQLite (simpler, no persistence across redeploys), skip this step and leave `DATABASE_URL` unset. The backend defaults to `sqlite+aiosqlite:///./data/spdr.db`.

---

## Step 3 — Deploy the Backend

### 3.1 Add the backend service

1. Click **New** → **GitHub Repo** and select your repository.
2. In the service settings:
   - **Name:** `spdr-backend`
   - **Root Directory:** `backend`
   - **Builder:** Dockerfile (Railway detects this automatically)
3. Click **Deploy**.

### 3.2 Set backend environment variables

Go to the `spdr-backend` service → **Variables** tab and add the following:

#### Required

| Variable | Value | Notes |
|----------|-------|-------|
| `ALLOWED_ORIGINS` | `https://spdr-frontend.up.railway.app` | Set after frontend is deployed (Step 4). Use a placeholder for now. |

> `DATABASE_URL` and `PORT` are injected by Railway automatically — do **not** set them manually.

#### Optional (but recommended for full functionality)

| Variable | Where to get it | Purpose |
|----------|-----------------|---------|
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com/) | AI-powered match summaries and predictions |
| `FOOTBALL_DATA_API_KEY` | [football-data.org/client/register](https://www.football-data.org/client/register) | Fixture and result collection (free tier available) |
| `ODDS_API_KEY` | [the-odds-api.com](https://the-odds-api.com/#get-access) | Live odds for EV calculations (free tier available) |
| `API_FOOTBALL_KEY` | [rapidapi.com/api-sports/api/api-football](https://rapidapi.com/api-sports/api/api-football) | Additional data for Saudi Pro League + MLS |

The app starts and serves predictions without any of these keys — missing keys simply disable the corresponding data collection features.

#### Optional app settings

| Variable | Default | Notes |
|----------|---------|-------|
| `APP_ENV` | `development` | Set to `production` for production deployments |
| `SEASON` | `2025` | Current football season |
| `QUARTER_KELLY` | `0.25` | Stake sizing multiplier (quarter-Kelly criterion) |

### 3.3 Note your backend domain

After the first successful deploy, go to `spdr-backend` → **Settings** → **Domains**. Copy the generated domain (e.g. `spdr-backend.up.railway.app`). You will need it in Step 4.

---

## Step 4 — Deploy the Frontend

### 4.1 Add the frontend service

1. Click **New** → **GitHub Repo** and select your repository again.
2. In the service settings:
   - **Name:** `spdr-frontend`
   - **Root Directory:** `frontend`
   - **Builder:** Dockerfile
3. Click **Deploy**.

### 4.2 Set frontend environment variables

Go to `spdr-frontend` → **Variables** tab and add:

| Variable | Value | Notes |
|----------|-------|-------|
| `NEXT_PUBLIC_API_URL` | `https://spdr-backend.up.railway.app` | Replace with your actual backend domain from Step 3.3 |

> `NEXT_PUBLIC_*` variables are embedded at **build time**. After setting or changing this variable, trigger a redeploy of the frontend service.

---

## Step 5 — Wire Up CORS

Now that both services are deployed and you have both domains, update the backend CORS setting:

1. Go to `spdr-backend` → **Variables**.
2. Update `ALLOWED_ORIGINS` to your frontend domain:
   ```
   ALLOWED_ORIGINS=https://spdr-frontend.up.railway.app
   ```
3. If you have a custom domain, include it too (comma-separated):
   ```
   ALLOWED_ORIGINS=https://spdr-frontend.up.railway.app,https://yourdomain.com
   ```
4. Railway will automatically redeploy the backend with the new value.

---

## Step 6 — Seed the Database

After both services are running, populate the database with fixtures and train the prediction model.

### Using Railway CLI

```bash
# Login and link to your project
railway login
railway link

# Seed fixtures and fetch data
railway run --service spdr-backend python scripts/seed_and_fetch.py

# Train the prediction model
railway run --service spdr-backend python -m app.ml.train
```

### Using Railway Shell (dashboard)

1. Go to `spdr-backend` → **Deploy** → click the active deployment.
2. Open a shell and run the commands above.

---

## Step 7 — Verify the Deployment

### Backend health check

Visit `https://spdr-backend.up.railway.app/health` — should return:
```json
{"status": "ok", "timestamp": "..."}
```

For a detailed check including database status:
```
https://spdr-backend.up.railway.app/health/detailed
```

### Frontend

Visit `https://spdr-frontend.up.railway.app` — you should see the Match Week page with fixtures loaded.

### API connectivity test

Open the browser console (F12) on the frontend and run:
```javascript
fetch('https://spdr-backend.up.railway.app/health')
  .then(r => r.json())
  .then(console.log)
```

If you see `{status: "ok", ...}` the frontend can reach the backend.

---

## Troubleshooting

### Frontend shows "Cannot reach API"

- Confirm `NEXT_PUBLIC_API_URL` is set correctly in the frontend service variables.
- Confirm the backend service is running (check its deploy logs).
- Redeploy the frontend after changing `NEXT_PUBLIC_API_URL` — it is baked in at build time.

### CORS errors in the browser console

- Confirm `ALLOWED_ORIGINS` in the backend service matches the exact origin the browser is using (including `https://` and no trailing slash).
- Redeploy the backend after updating `ALLOWED_ORIGINS`.

### Database connection errors

- Confirm the PostgreSQL plugin is attached to the same Railway project.
- Check that `DATABASE_URL` appears in the backend service's variable list (it should be injected automatically).
- View backend logs: `railway logs --service spdr-backend`

### No fixtures or predictions showing

The database is empty on first deploy. Run the seed script (Step 6).

### Build failures

- **Backend:** Check `requirements.txt` is up to date.
- **Frontend:** Ensure Node.js 18+ is used (the Dockerfile specifies `node:18-alpine`).

---

## Getting API Keys

| Service | Free Tier | Sign-up URL |
|---------|-----------|-------------|
| Anthropic (Claude) | $5 free credit | [console.anthropic.com](https://console.anthropic.com/) |
| football-data.org | 10 req/min, major leagues | [football-data.org/client/register](https://www.football-data.org/client/register) |
| The Odds API | 500 req/month | [the-odds-api.com](https://the-odds-api.com/#get-access) |
| API-Football (RapidAPI) | 100 req/day | [rapidapi.com/api-sports/api/api-football](https://rapidapi.com/api-sports/api/api-football) |

All four are optional. The app runs without them — missing keys disable the corresponding data collection features and the AI narrative summaries, but core predictions still work from seeded data.

---

## Environment Variable Reference

### Backend (`spdr-backend` service)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Auto-injected | SQLite | PostgreSQL connection string (injected by Railway PostgreSQL plugin) |
| `ALLOWED_ORIGINS` | Yes (production) | `http://localhost:3000` | Comma-separated list of allowed frontend origins |
| `PORT` | Auto-injected | `8000` | Server port (injected by Railway — do not set manually) |
| `ANTHROPIC_API_KEY` | No | — | Claude API key for AI predictions |
| `FOOTBALL_DATA_API_KEY` | No | — | football-data.org API key |
| `ODDS_API_KEY` | No | — | The Odds API key |
| `API_FOOTBALL_KEY` | No | — | API-Football (RapidAPI) key |
| `APP_ENV` | No | `development` | Set to `production` in production |
| `SEASON` | No | `2025` | Current football season |
| `QUARTER_KELLY` | No | `0.25` | Kelly criterion multiplier |

### Frontend (`spdr-frontend` service)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `NEXT_PUBLIC_API_URL` | Yes (production) | `http://localhost:8000` | Backend API base URL — must be set before build |

---

## Useful Railway CLI Commands

```bash
# Authenticate
railway login

# Link to a project
railway link

# View logs for a service
railway logs --service spdr-backend

# Run a one-off command on a service
railway run --service spdr-backend python scripts/seed_and_fetch.py

# Open the Railway dashboard for the linked project
railway open
```

---

## Cost Estimate

Railway's free tier includes $5 of credit per month, which covers:

- Two services (backend + frontend) at low traffic
- One PostgreSQL database

For moderate production traffic, expect ~$5–10/month per service on the Hobby plan. See [railway.app/pricing](https://railway.app/pricing) for current rates.
