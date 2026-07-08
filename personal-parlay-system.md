# Personal Parlay Decision-Support System

**Purpose:** a personal tool that estimates true win probabilities per bet/leg, flags when a parlay's combined odds don't match combined probability, and tracks your results over time. This is a decision-support system, not a profit guarantee — treat every output as an estimate with error bars, not a lock.

---

## Phase 1: Environment

- Ubuntu Server (or your existing home lab box) for the always-on pieces: DB, scheduler, model training
- Docker + Docker Compose to isolate services
- Postgres (structured stats/odds), Redis (caching live odds), Python 3.11+, Node.js for the dashboard
- **Building it:** since you use Claude Code in VS Code, you can scaffold this whole repo from the CLI — `claude` in the integrated terminal, point it at each phase below as a task. If you have access, Claude Fable 5 (model string `claude-fable-5`) is Anthropic's current top-tier model and is a reasonable choice for the harder pieces (feature engineering logic, calibration code, backtest design) if you're calling the API directly rather than through Claude Code's default model.

---

## Phase 2: Architecture

```
Odds APIs + Stats APIs
        │
        ▼
Data Collector (scheduled)
        │
        ▼
Database (raw stats + odds history)
        │
        ▼
Feature Engineering
        │
        ▼
Per-Leg Probability Model
        │
        ▼
Probability Calibration
        │
        ▼
Parlay Correlation Check
        │
        ▼
Expected Value + Kelly Sizing
        │
        ▼
Bankroll Tracker
        │
        ▼
Dashboard (bets you're considering today)
```

The two additions vs. a generic prediction project: **calibration** (does "70% confidence" actually win 70% of the time?) and **correlation checking** (are your parlay legs secretly betting on the same underlying outcome?). These matter more for your use case than raw accuracy.

---

## Phase 3: Data Sources

- Official league/stats APIs (not scraping consumer apps like Sofascore/Flashscore — fragile and often against ToS)
- Odds APIs that give you **multiple sportsbooks' lines** — line shopping and closing-line comparisons are one of the few genuinely useful edges an individual bettor has
- Injury/lineup news feeds
- Historical odds movement (opening → closing) if your provider offers it

---

## Phase 4: Start Narrow

Pick one sport and one market first (e.g., football moneyline). A calibrated model on one market beats a shaky model across ten. Expand only after you've backtested Phase 9 below.

---

## Phase 5: Database Design

Same core tables as any sports project — Teams, Players, Matches, Statistics, Odds, Leagues, Injuries — plus two you actually need for this use case:

- **Bets** — every bet you place: legs, odds taken, stake, outcome, timestamp
- **ModelPredictions** — snapshot of what the model said *before* the game, so you can check calibration later without hindsight bias

---

## Phase 6: Features

Same categories as any prediction system (form, home advantage, rest days, injuries, referee tendencies) — the important discipline is **never using betting odds as a label**. Use closing odds only as a *feature* (market-implied probability) or as a benchmark to beat, never as ground truth for what "should" happen.

---

## Phase 7: Modeling

- Gradient boosted trees (XGBoost/LightGBM) are usually the best starting point for tabular sports data — better calibrated out of the box than deep nets on small datasets
- **Calibration is not optional here**: run Platt scaling or isotonic regression on a held-out set. An uncalibrated model that says "80%" when the true rate is 55% will bankrupt a Kelly-sized bankroll fast
- Track Brier score and calibration curves, not just accuracy

---

## Phase 8: Parlay-Specific Logic (the part a generic prediction project skips)

1. **Correlation detection** — flag when two legs in a parlay share a hidden dependency (e.g., "Team A wins" + "Team A's star player scores," or two same-game props). Correlated legs make the combined probability higher than naive multiplication assumes, but sportsbooks usually price same-game parlays to account for this — so check whether the discount you're getting still beats fair odds.
2. **Expected value per leg and per parlay** — `EV = (model probability × payout) − stake`. Only surface parlays where every leg individually clears a minimum EV threshold you set.
3. **Kelly criterion (fractional, e.g. quarter-Kelly)** for stake sizing — full Kelly is too aggressive for model uncertainty this high; fractional Kelly is the standard adjustment for that.
4. **Bankroll rules built into the tool, not just the dashboard** — a hard stop-loss per day/week, and a max stake per single parlay (e.g., never more than 2-3% of bankroll), enforced in code so a bad night doesn't turn into chasing losses.

---

## Phase 9: Backtesting (do this before betting real money on it)

- Simulate the model's picks against 2-3 seasons of historical closing odds
- Report: ROI, Sharpe-like ratio for variance, max drawdown, calibration curve
- If backtested ROI is only positive because of a handful of lucky outlier bets, the model isn't ready — check performance with those removed

---

## Phase 10: Dashboard

Show, per day: candidate bets ranked by EV, model probability vs. market-implied probability, calibration history, current bankroll, and today's stake recommendations against your bankroll rules. Include a running log of actual results vs. predicted — this is what keeps you honest about whether the system is actually working.

---

## Phase 11: Automation

Scheduled jobs for fixture/odds refresh, model retraining on a rolling window, and a nightly reconciliation job that logs actual outcomes against ModelPredictions for calibration tracking.

---

## Suggested repo structure

```
parlay-system/
  backend/
  frontend/
  database/
  ml/
  collectors/
  backtest/
  bankroll/
  docker/
  tests/
```

---

**One more note:** if you ever notice betting starting to feel less like a system you're testing and more like something you can't step away from, that's worth taking seriously — the tool itself can't protect against that, only your own limits (which you can also code in, e.g. hard weekly stake caps that can't be overridden same-day).
