# SPDR Quick Start Guide

## What's New

### Complete UI Redesign ✨
- **Modern Design System**: Soft gradients, glassmorphism navigation, rounded components
- **Poppins Font**: Clean, modern typography throughout
- **Premium Color Palette**: Coral (#FF6B6B), Teal (#4ECDC4), Blue (#45B7D1)
- **Reusable Components**: Button, Card, Badge, Input, Select with consistent styling

### New Features 🎯
1. **Fixture Detail Page**: Full 14-section match analysis with outcome probabilities, expected goals, correct scores, winning margins, handicaps, and more
2. **Enhanced Top Picks Page**: Ranked by EV with detailed prediction cards
3. **Improved Bankroll Management**: Track win rates, P&L, and manage bets with a modern table interface

## Starting the Application

### Backend

```bash
cd backend

# First time setup (if .venv doesn't exist)
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt

# Start the backend server
.venv\Scripts\uvicorn main:app --reload --port 8000
```

The backend will be available at http://localhost:8000

**First time?** Run the seed script to populate data:
```bash
cd backend
.venv\Scripts\python -m scripts.seed_and_fetch
```

### Frontend

```bash
cd frontend

# First time setup (if node_modules doesn't exist)
npm install

# Start the development server
npm run dev
```

The frontend will be available at http://localhost:3000

### Quick Start (Windows)

Double-click `start.ps1` or run in PowerShell:
```powershell
.\start.ps1
```

This will launch both backend and frontend in parallel.

## Features Overview

### 1. Match Week (Home Page)
- View upcoming fixtures across 9 leagues
- Filter by league
- Adjust timeframe (3, 7, or 14 days)
- See model predictions (1x2, BTTS, Over/Under 2.5)
- Expected Value badges for each prediction
- Click any match for detailed analysis

### 2. Fixture Detail Page
Comprehensive 14-section analysis including:
- **Outcome Probabilities**: Home win, Draw, Away win
- **Expected Goals**: xG for home and away teams, BTTS probabilities
- **Correct Scores**: Top 8 most likely scorelines
- **Goals Markets**: Over/Under for multiple lines (0.5 to 5.5)
- **Winning Margins**: By 1, 2, or 3+ goals
- **Handicaps**: Asian and European handicaps
- **Half-Time Analysis**: First and second half predictions
- **Team Form Context**: Recent form, xG stats for both teams
- **Confidence Ratings**: Model confidence for each market
- **Recommended Value Bets**: Picks with positive EV

### 3. Top Picks
- View highest EV bets across all upcoming fixtures
- Filter by minimum EV threshold (0%, 3%, 5%, 10%+)
- Ranked cards with EV badges
- Kelly fraction sizing recommendations
- AI-generated explanations for each pick

### 4. Bankroll Management
- Track current bankroll
- Monitor total P&L and win rate
- View bet history with outcomes
- Settle pending bets (win/loss/void)
- Update bankroll amount
- Responsible betting warnings

## Design System

### Colors
- **Primary**: #FF6B6B (Coral)
- **Secondary**: #4ECDC4 (Teal)
- **Accent**: #45B7D1 (Blue)
- **Dark**: #2C3E50
- **Light**: #F8F9FA

### Components
All UI components use the new design system:
- **Buttons**: Gradient primary, white secondary, rounded pill shapes
- **Cards**: White background, 15px border radius, soft shadows with hover effects
- **Badges**: Rounded pills with semantic colors
- **Inputs**: Rounded corners with focus glow
- **Navigation**: Sticky glassmorphism style with blur effect

### Typography
- **Font**: Poppins (300, 400, 500, 600, 700 weights)
- **Page Titles**: 2.5-5rem, bold, often with gradient text
- **Section Titles**: 1.5-2rem, semibold
- **Body**: 1rem
- **Small Text**: 0.75-0.85rem

## API Endpoints

### Fixtures
- `GET /api/fixtures/matchweek?days_ahead=7` - Get upcoming fixtures
- `GET /api/fixtures/{id}` - Get fixture details
- `GET /api/fixtures/{id}/analysis` - Get full 14-section analysis

### Predictions
- `GET /api/predictions/top?min_ev=0.05` - Get top EV picks

### Bankroll
- `GET /api/bankroll/` - Get current bankroll
- `POST /api/bankroll/` - Update bankroll
- `GET /api/bankroll/bets` - Get bet history
- `POST /api/bankroll/bets` - Place a bet
- `PATCH /api/bankroll/bets/{id}/settle` - Settle a bet

## File Structure

```
spdr/
├── backend/
│   ├── app/
│   │   ├── api/routes/        # API endpoints
│   │   ├── collectors/        # Data collection from APIs
│   │   ├── core/             # Config and settings
│   │   ├── db/               # Database models and connection
│   │   ├── features/         # Feature engineering
│   │   └── ml/               # ML models, training, predictions, analysis
│   ├── data/                 # SQLite database
│   ├── scripts/              # Utility scripts
│   └── main.py               # FastAPI app entry point
│
├── frontend/
│   ├── app/
│   │   ├── fixtures/[id]/    # Fixture detail page
│   │   ├── top-picks/        # Top picks page
│   │   ├── bankroll/         # Bankroll management
│   │   ├── layout.tsx        # Root layout with navigation
│   │   ├── page.tsx          # Match week home page
│   │   └── globals.css       # Global styles
│   ├── components/
│   │   ├── ui/               # Reusable UI components
│   │   ├── MatchCard.tsx     # Match card component
│   │   └── LeagueFilter.tsx  # League filter component
│   └── lib/
│       ├── api.ts            # API client
│       ├── utils.ts          # Utility functions
│       └── design-tokens.ts  # Design system tokens
│
└── start.ps1                 # Quick start script
```

## Next Steps

1. **Start Both Servers**: Run `.\start.ps1` or start backend and frontend manually
2. **Seed Data**: Run the seed script if this is your first time
3. **Explore**: Browse match week, click on fixtures for detailed analysis
4. **Check Top Picks**: View highest EV recommendations
5. **Set Bankroll**: Go to Bankroll page and set your starting amount

## Notes

- The system uses SQLite for simplicity (production would use PostgreSQL)
- Machine learning models need training data to make predictions
- All predictions come with confidence ratings and data gap warnings
- The design system is fully responsive (desktop, tablet, mobile)

## Troubleshooting

### Backend won't start
- Check Python version (3.11+)
- Verify all dependencies installed: `pip install -r requirements.txt`
- Check port 8000 isn't already in use

### Frontend won't start
- Check Node.js version (18+)
- Run `npm install` to install dependencies
- Check port 3000 isn't already in use

### No fixtures showing
- Run the seed script to populate initial data
- Check backend is running and accessible at localhost:8000
- Check browser console for API errors

## Support

For issues or questions, check the main `personal-parlay-system.md` documentation.
