"""
Bootstrap script: fetch current season fixtures + one previous season for training data.
The football-data.org free tier allows current + 1 previous season only.
Rate limit: 10 req/min — the collector adds 12s delays automatically.
WC 2026 is included for live testing during July 2026.

Usage:
  cd backend
  python -m scripts.seed_and_fetch
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import init_db, AsyncSessionLocal
from app.core.config import settings
from app.collectors import football_data, api_football
from app.collectors.odds_api import fetch_odds_for_league

FD_LEAGUES = ["PL", "PD", "SA", "BL1", "FL1", "CL", "EL"]
APF_LEAGUES = ["SPL", "MLS"]
WC_SEASON = "2026"

# Free tier: current season + one previous only
CURRENT_SEASON = settings.SEASON                       # "2025" (2025/26 club season)
PREVIOUS_SEASON = str(int(settings.SEASON) - 1)       # "2024" (2024/25 — training data)


async def _run_with_session(coro_fn):
    """Run an async function with its own fresh session — errors don't poison other calls."""
    async with AsyncSessionLocal() as db:
        return await coro_fn(db)


async def main():
    print("Initialising database...")
    await init_db()

    # ── World Cup 2026 (active tournament) ────────────────────────────────────
    print(f"\nFetching FIFA World Cup 2026 (WC)...")
    print("  This is the live tournament — group results + remaining KO fixtures")
    try:
        n = await _run_with_session(lambda db: football_data.fetch_fixtures(db, "WC", WC_SEASON))
        print(f"  [WC] {n} matches upserted")
    except Exception as e:
        print(f"  [WC] WARN: {e}")

    # ── Previous club season (training data) ──────────────────────────────────
    print(f"\nFetching previous club season {PREVIOUS_SEASON} (training data)...")
    print("  12s delay between each league to respect 10 req/min rate limit")
    for code in FD_LEAGUES:
        try:
            n = await _run_with_session(lambda db: football_data.fetch_fixtures(db, code, PREVIOUS_SEASON))
            print(f"  [{code}] {n} matches upserted")
        except Exception as e:
            print(f"  [{code}] WARN: {e}")

    # ── Current club season (upcoming fixtures, resumes Aug 2026) ─────────────
    print(f"\nFetching current club season {CURRENT_SEASON} (upcoming fixtures)...")
    for code in FD_LEAGUES:
        try:
            n = await _run_with_session(lambda db: football_data.fetch_fixtures(db, code, CURRENT_SEASON))
            print(f"  [{code}] {n} fixtures")
        except Exception as e:
            print(f"  [{code}] WARN: {e}")

    # ── Saudi + MLS via API-Football ───────────────────────────────────────────
    print("\nFetching Saudi Pro League + MLS...")
    print("  (Requires API-Football subscription at rapidapi.com/api-sports/api/api-football)")
    for code in APF_LEAGUES:
        for season in [int(PREVIOUS_SEASON), int(CURRENT_SEASON)]:
            try:
                async with AsyncSessionLocal() as db:
                    n = await api_football.fetch_fixtures(db, code, season)
                    await api_football.fetch_results(db, code, season)
                print(f"  [{code}] season {season}: {n} fixtures")
            except Exception as e:
                print(f"  [{code}] season {season} WARN: {e}")

    # ── Pre-match odds ─────────────────────────────────────────────────────────
    print("\nFetching pre-match odds...")
    all_leagues = FD_LEAGUES + APF_LEAGUES + ["WC"]
    for code in all_leagues:
        try:
            n = await _run_with_session(lambda db: fetch_odds_for_league(db, code))
            print(f"  [{code}] {n} odds rows")
        except Exception as e:
            print(f"  [{code}] WARN: {e}")

    print("\nSeed complete.")
    print("\nNext steps:")
    print("  1. Train the model:  python -m app.ml.train")
    print("  2. Open dashboard:   http://localhost:3000")


if __name__ == "__main__":
    asyncio.run(main())
