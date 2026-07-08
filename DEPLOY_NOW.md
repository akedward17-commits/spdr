# Deploy SPDR to Railway - Quick Start

Follow these steps in order to deploy your SPDR system online.

## ✅ Pre-Deployment Complete

- ✅ Database seeded (1.3MB with World Cup data)
- ✅ Model trained successfully
- ✅ Railway configuration files created
- ✅ PostgreSQL support added
- ✅ Docker files ready

---

## Step 1: Push Code to GitHub (5 minutes)

### 1.1 Create GitHub Repository

1. Go to: https://github.com/new
2. Repository name: **`spdr`**
3. Privacy: **Private** (recommended)
4. Click "Create repository"

### 1.2 Push Your Code

Open Git Bash (or terminal) in `C:\Users\OX\Desktop\spdr`:

```bash
# Initialize git
git init

# Create .gitignore (if doesn't exist)
echo "*.pyc
__pycache__/
.venv/
node_modules/
.next/
.env
.env.local
*.db
data/*.db" > .gitignore

# Add all files
git add .

# Commit
git commit -m "Initial commit - SPDR system"

# Add your GitHub remote (REPLACE WITH YOUR URL)
git remote add origin https://github.com/YOUR_USERNAME/spdr.git

# Push
git branch -M main
git push -u origin main
```

**Note**: Replace `YOUR_USERNAME` with your actual GitHub username.

---

## Step 2: Create Railway Account (2 minutes)

1. Go to: https://railway.app/
2. Click **"Login"**
3. Choose **"Login with GitHub"**
4. Authorize Railway to access your GitHub account

---

## Step 3: Deploy Backend (10 minutes)

### 3.1 Create New Project

1. In Railway dashboard: Click **"+ New Project"**
2. Select **"Deploy from GitHub repo"**
3. Choose **`spdr`** repository
4. Railway will ask which service to deploy first

### 3.2 Deploy Backend Service

1. Railway detects `backend/Dockerfile`
2. Click **"Deploy"** for backend
3. Wait for build to complete (~2-3 minutes)

### 3.3 Add PostgreSQL Database

1. In your Railway project, click **"+ New"**
2. Select **"Database"** → **"Add PostgreSQL"**
3. Railway creates database automatically
4. It will auto-inject `DATABASE_URL` into your backend

### 3.4 Configure Backend Settings

1. Click on your **backend service**
2. Go to **"Settings"** tab
3. Update:
   - **Service Name**: `spdr-backend`
   - **Root Directory**: `/backend`

4. Go to **"Variables"** tab and add:
```
PORT=8000
```

5. Click **"Deploy"** to restart with new settings

### 3.5 Seed Database

Once backend is running, seed the database:

**Install Railway CLI** (if not installed):
```bash
npm install -g @railway/cli
```

**Run seed commands**:
```bash
# Login to Railway
railway login

# Link your project
railway link
# (Select your spdr project and backend service)

# Seed database
railway run python scripts/seed_and_fetch.py

# Train model
railway run python -m app.ml.train
```

### 3.6 Get Backend URL

1. In backend service → **"Settings"** → **"Networking"**
2. Note the URL: `https://YOUR-BACKEND.railway.app`
3. Test it: Visit `https://YOUR-BACKEND.railway.app/health`
   - Should return: `{"status":"ok", "timestamp":"..."}`

---

## Step 4: Deploy Frontend (10 minutes)

### 4.1 Deploy Frontend Service

1. In Railway project, click **"+ New"**
2. Select **"GitHub Repo"**
3. Choose **`spdr`** repository again
4. Railway detects `frontend/Dockerfile`
5. Click **"Deploy"**

### 4.2 Configure Frontend Settings

1. Click on **frontend service**
2. Go to **"Settings"** tab:
   - **Service Name**: `spdr-frontend`
   - **Root Directory**: `/frontend`

3. Go to **"Variables"** tab and add:
```
NEXT_PUBLIC_API_URL=https://YOUR-BACKEND.railway.app
```
**(Replace with your actual backend URL from Step 3.6)**

4. Click **"Deploy"** to rebuild with environment variable

### 4.3 Get Frontend URL

1. In frontend service → **"Settings"** → **"Networking"**
2. Note the URL: `https://YOUR-FRONTEND.railway.app`
3. Click **"Generate Domain"** if no domain exists

---

## Step 5: Update CORS (5 minutes)

Your backend needs to allow requests from your frontend.

### Option A: Update via Railway Variables

1. Go to backend service → **"Variables"**
2. Add or update:
```
ALLOWED_ORIGINS=https://YOUR-FRONTEND.railway.app
```

### Option B: Update Code (Recommended)

1. Edit `backend/main.py`
2. Find the CORS middleware section:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # ← Update this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

3. Change to:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # Local development
        "https://YOUR-FRONTEND.railway.app",  # Production
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

4. Commit and push:
```bash
git add backend/main.py
git commit -m "Update CORS for production"
git push
```

Railway will auto-deploy when you push to GitHub!

---

## Step 6: Verify Deployment (5 minutes)

### 6.1 Test Backend

Visit: `https://YOUR-BACKEND.railway.app/health/detailed`

Should show:
```json
{
  "status": "healthy",
  "timestamp": "2024-...",
  "checks": {
    "database": {"status": "healthy"},
    "predictions": {"status": "healthy"},
    ...
  }
}
```

### 6.2 Test Frontend

1. Visit: `https://YOUR-FRONTEND.railway.app`
2. Should see the Match Week page
3. Click on a match → should show full analysis with advanced predictions
4. Check "Top Picks" page
5. Check "Bankroll" page

### 6.3 Check Browser Console

Press F12 → Console tab
- Should see NO errors
- If there are CORS errors, revisit Step 5

---

## Step 7: Enable Auto-Deploy (Optional but Recommended)

Railway automatically redeploys when you push to GitHub:

1. Make a change to any file
2. Commit and push:
```bash
git add .
git commit -m "Test auto-deploy"
git push
```

3. Watch Railway dashboard - it will rebuild automatically!

---

## 🎉 You're Live!

Your SPDR system is now deployed online at:
- **Backend**: `https://YOUR-BACKEND.railway.app`
- **Frontend**: `https://YOUR-FRONTEND.railway.app`

### Share Your App

You can share the frontend URL with anyone. They can:
- View upcoming matches
- See predictions and analysis
- Check top EV picks
- Use the bankroll tracker

---

## Troubleshooting

### Backend Won't Start

**Check logs**:
1. Railway dashboard → Backend service → **"Deployments"** → Click latest deployment → **"View Logs"**

**Common issues**:
- Database connection failed → Make sure PostgreSQL is added and DATABASE_URL is injected
- Import errors → Check all dependencies in requirements.txt
- Port issues → Railway auto-provides PORT environment variable

### Frontend Shows API Errors

**Check**:
1. `NEXT_PUBLIC_API_URL` is set correctly in frontend variables
2. CORS is configured in backend
3. Backend health endpoint works: `/health/detailed`

### Database is Empty

**Seed the database**:
```bash
railway link  # Link to your project
railway run --service spdr-backend python scripts/seed_and_fetch.py
railway run --service spdr-backend python -m app.ml.train
```

### Can't Access Railway CLI

**Install**:
```bash
npm install -g @railway/cli
```

**Login**:
```bash
railway login
```

---

## Cost Monitoring

**Free Tier**:
- Railway gives $5/month free credit
- Your setup uses ~2-3 services
- Monitor usage in Railway dashboard → **"Usage"**

**Upgrade if needed**:
- If you exceed free tier, Railway will prompt you
- Costs are ~$5-10/month for small apps

---

## Next Steps

After successful deployment:

1. ✅ **Monitor performance**: Railway → "Metrics" tab
2. ✅ **Set up alerts**: Railway → "Settings" → "Notifications"
3. ✅ **Add custom domain** (optional): Railway → "Settings" → "Domains"
4. ✅ **Schedule data updates**: Use Railway Cron Jobs to refresh fixtures daily
5. ✅ **Backup database**: Set up automated PostgreSQL backups

---

## Need Help?

- **Railway Documentation**: https://docs.railway.app/
- **Railway Discord**: https://discord.gg/railway
- **Check deployment logs**: Railway dashboard → Service → Deployments → Logs

Good luck! Your SPDR system should now be live and accessible worldwide. 🚀
