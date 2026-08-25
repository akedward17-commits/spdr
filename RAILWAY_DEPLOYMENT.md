# Railway Deployment Guide for SPDR

Complete step-by-step guide to deploy SPDR to Railway.app

## Prerequisites

- ✅ Railway configuration files created
- ✅ Database seeded locally (data/spdr.db exists)
- ✅ Model trained
- GitHub account (for code deployment)
- Railway account (free to create)

---

## Step 1: Push Code to GitHub

### 1.1 Create GitHub Repository

1. Go to https://github.com/new
2. Repository name: `spdr` (or your choice)
3. Make it **Private** (recommended for betting apps)
4. Don't initialize with README (we already have code)
5. Click "Create repository"

### 1.2 Push Your Code

Open terminal in your project root (`C:\Users\OX\Desktop\spdr`):

```bash
# Initialize git (if not already done)
git init

# Create .gitignore
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
.venv/
*.db-journal
.env
.env.local

# Node
node_modules/
.next/
out/
.env*.local

# IDEs
.vscode/
.idea/
*.swp

# OS
.DS_Store
Thumbs.db
EOF

# Add all files
git add .

# Commit
git commit -m "Initial commit - SPDR betting system"

# Add remote (replace with YOUR repository URL from GitHub)
git remote add origin https://github.com/YOUR_USERNAME/spdr.git

# Push to GitHub
git branch -M main
git push -u origin main
```

**Important**: The database file (`backend/data/spdr.db`) will NOT be pushed to GitHub (it's gitignored). We'll handle this in Railway.

---

## Step 2: Create Railway Account

1. Go to https://railway.app/
2. Click "Start a New Project"
3. Sign in with GitHub
4. Grant Railway access to your repositories

---

## Step 3: Deploy Backend

### 3.1 Create Backend Service

1. In Railway dashboard, click **"New Project"**
2. Select **"Deploy from GitHub repo"**
3. Choose your `spdr` repository
4. Railway will detect it's a monorepo with multiple Dockerfiles

### 3.2 Configure Backend Service

1. Click **"Add Service"** → **"GitHub Repo"**
2. Select your `spdr` repository
3. In service settings:
   - **Name**: `spdr-backend`
   - **Root Directory**: `/backend`
   - **Builder**: Dockerfile
   - Click **"Save"**

### 3.3 Set Environment Variables

In the `spdr-backend` service settings, click **"Variables"** tab and add:

```
PORT=8000
DATABASE_URL=sqlite:///data/spdr.db
ALLOWED_ORIGINS=*
```

**Note**: We'll update `ALLOWED_ORIGINS` after frontend is deployed

### 3.4 Upload Database File

Since the database isn't in GitHub, we need to manually upload it:

**Option A: Use Railway CLI (Recommended)**

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Link to your project
railway link

# Select backend service
railway service

# Upload database
railway run --service spdr-backend sh -c "mkdir -p data"
# Then use Railway's volume mount or database migration
```

**Option B: Use PostgreSQL (Better for Production)**

Instead of SQLite, use Railway's PostgreSQL:

1. Click **"New"** → **"Database"** → **"Add PostgreSQL"**
2. Railway will create a PostgreSQL instance
3. Update environment variables:
   ```
   DATABASE_URL={RAILWAY_PROVIDED_POSTGRES_URL}
   ```
4. Migrate data from SQLite to PostgreSQL (we'll create migration script)

**For Now**: Let's use Option B (PostgreSQL) as it's more reliable for production.

---

## Step 4: Deploy Frontend

### 4.1 Create Frontend Service

1. In same Railway project, click **"New Service"**
2. Select **"GitHub Repo"** again
3. Choose `spdr` repository
4. In service settings:
   - **Name**: `spdr-frontend`
   - **Root Directory**: `/frontend`
   - **Builder**: Dockerfile
   - Click **"Save"**

### 4.2 Set Environment Variables

In `spdr-frontend` service settings, **"Variables"** tab:

```
NEXT_PUBLIC_API_URL=https://YOUR_BACKEND_URL.railway.app
```

**Note**: Replace `YOUR_BACKEND_URL` with the actual Railway domain of your backend service (found in backend service settings → "Domains")

---

## Step 5: Setup PostgreSQL Database

### 5.1 Add PostgreSQL

1. Click **"New"** → **"Database"** → **"Add PostgreSQL"**
2. Railway will provision a PostgreSQL database
3. Note the connection URL (Railway will inject it as `DATABASE_URL`)

### 5.2 Create Migration Script

Since we're moving from SQLite to PostgreSQL, create a migration script:

**File**: `backend/scripts/migrate_to_postgres.py`

```python
"""
Migrate data from SQLite to PostgreSQL
Run this once after deploying to Railway with PostgreSQL
"""
import asyncio
import os
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# Source: SQLite (local)
SQLITE_URL = "sqlite:///data/spdr.db"

# Target: PostgreSQL (Railway)
POSTGRES_URL = os.getenv("DATABASE_URL", "")

# Railway provides DATABASE_URL like: postgresql://...
# SQLAlchemy async needs: postgresql+asyncpg://...
if POSTGRES_URL.startswith("postgresql://"):
    POSTGRES_URL_ASYNC = POSTGRES_URL.replace("postgresql://", "postgresql+asyncpg://")
else:
    POSTGRES_URL_ASYNC = POSTGRES_URL

async def migrate():
    print("Starting migration from SQLite to PostgreSQL...")
    print(f"Source: {SQLITE_URL}")
    print(f"Target: PostgreSQL (Railway)")

    # TODO: Implement data migration
    # For now, we'll seed PostgreSQL directly on Railway
    print("Migration placeholder - run seed script on Railway instead")

if __name__ == "__main__":
    asyncio.run(migrate())
```

### 5.3 Update Backend Database Configuration

Railway automatically injects `DATABASE_URL` for PostgreSQL. Update `backend/app/db/database.py` to handle both SQLite and PostgreSQL:

The current setup should already work, but verify the connection string is correct.

### 5.4 Seed Database on Railway

After deployment, run the seed script on Railway:

```bash
# Using Railway CLI
railway run --service spdr-backend python scripts/seed_and_fetch.py

# Train model
railway run --service spdr-backend python -m app.ml.train
```

---

## Step 6: Configure CORS

### 6.1 Update Backend CORS Settings

Once frontend is deployed and you have its Railway URL:

1. Go to backend service → **"Variables"**
2. Update:
   ```
   ALLOWED_ORIGINS=https://YOUR_FRONTEND_URL.railway.app
   ```
   Comma-separate multiple origins if needed. The backend reads this at startup,
   so a restart (which Railway triggers automatically on variable save) is enough
   — no code change or redeploy required.

---

## Step 7: Verify Deployment

### 7.1 Check Backend Health

Visit: `https://YOUR_BACKEND_URL.railway.app/health/detailed`

Should return:
```json
{
  "status": "healthy",
  "timestamp": "2024-...",
  "version": "0.1.0",
  "checks": {...}
}
```

### 7.2 Check Frontend

Visit: `https://YOUR_FRONTEND_URL.railway.app`

You should see:
- Match Week page loads
- Fixtures display
- Clicking on a match shows analysis

### 7.3 Test API Connection

In browser console (F12) on frontend:
```javascript
fetch('https://YOUR_BACKEND_URL.railway.app/health')
  .then(r => r.json())
  .then(console.log)
```

Should log: `{status: "ok", timestamp: "..."}`

---

## Step 8: Custom Domain (Optional)

### 8.1 Add Custom Domain

1. In Railway project → **"Settings"**
2. Click **"Domains"**
3. Add your custom domain: `spdr.yourdomain.com`
4. Railway provides DNS records to add to your domain registrar

### 8.2 Update CORS

After custom domain is active:
1. Update backend `ALLOWED_ORIGINS` to include your custom domain
2. Redeploy if needed

---

## Troubleshooting

### Backend Not Starting

**Check logs**:
```bash
railway logs --service spdr-backend
```

Common issues:
- Database connection failed → Check DATABASE_URL
- Import errors → Check requirements.txt
- Port binding → Railway provides PORT env var automatically

### Frontend 500 Errors

**Common issues**:
- API URL incorrect → Check `NEXT_PUBLIC_API_URL` environment variable
- CORS errors → Update backend CORS settings
- Build failed → Check Node version (18+ required)

### Database Empty

If fixtures/predictions not showing:
```bash
# Seed database on Railway
railway run --service spdr-backend python scripts/seed_and_fetch.py

# Train model
railway run --service spdr-backend python -m app.ml.train
```

---

## Cost Estimation

**Railway Free Tier**:
- $5 credit/month (enough for hobby projects)
- Two services (backend + frontend) + PostgreSQL
- Should stay within free tier for moderate traffic

**Paid Plan** (if needed):
- $5/month per service after free tier
- Better for production with high traffic

---

## Next Steps After Deployment

1. ✅ Verify all pages work
2. ✅ Run performance test: `python tests/performance/test_performance.py --url https://YOUR_BACKEND_URL.railway.app`
3. ✅ Setup monitoring (Railway provides built-in metrics)
4. ✅ Schedule data updates (use Railway Cron Jobs)
5. ✅ Backup database regularly

---

## Quick Reference

**Railway Commands**:
```bash
# Login
railway login

# Link project
railway link

# View logs
railway logs

# Run command on service
railway run --service spdr-backend <command>

# Open service in browser
railway open
```

**Important URLs**:
- Railway Dashboard: https://railway.app/dashboard
- Your Backend: `https://{SERVICE_ID}.railway.app`
- Your Frontend: `https://{SERVICE_ID}.railway.app`

---

## Support

If you encounter issues:
1. Check Railway logs: `railway logs`
2. Check Railway status: https://status.railway.app/
3. Railway Discord: https://discord.gg/railway
4. Review this guide's troubleshooting section

Good luck with your deployment! 🚀
