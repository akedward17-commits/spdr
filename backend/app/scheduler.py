"""
Weekly scheduled jobs:
  - Monday 06:00: fetch upcoming fixtures for all leagues
  - Monday 07:00: fetch pre-match odds
  - Monday 08:00: run predictions for all upcoming fixtures
  - Daily 02:00:  update finished match scores (for calibration tracking)
"""
import asyncio
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.db.database import AsyncSessionLocal
from app.core.config import settings

log = logging.getLogger(__name__)

ALL_FD_LEAGUES = ["PL", "PD", "SA", "BL1", "FL1", "CL", "EL"]
ALL_APF_LEAGUES = ["SPL", "MLS"]
ALL_LEAGUES = ALL_FD_LEAGUES + ALL_APF_LEAGUES


async def job_fetch_fixtures():
    from app.collectors import football_data, api_football
    async with AsyncSessionLocal() as db:
        for code in ALL_FD_LEAGUES:
            try:
                n = await football_data.fetch_fixtures(db, code, settings.SEASON)
                log.info(f"fixtures [{code}]: {n} upserted")
            except Exception as e:
                log.error(f"fixtures [{code}] failed: {e}")

        for code in ALL_APF_LEAGUES:
            try:
                n = await api_football.fetch_fixtures(db, code, int(settings.SEASON))
                log.info(f"fixtures [{code}]: {n} upserted")
            except Exception as e:
                log.error(f"fixtures [{code}] failed: {e}")


async def job_fetch_odds():
    from app.collectors.odds_api import fetch_odds_for_league
    async with AsyncSessionLocal() as db:
        for code in ALL_LEAGUES:
            try:
                n = await fetch_odds_for_league(db, code)
                log.info(f"odds [{code}]: {n} upserted")
            except Exception as e:
                log.error(f"odds [{code}] failed: {e}")


async def job_run_predictions():
    from sqlalchemy import select
    from datetime import datetime, timedelta
    from app.db.models import Fixture
    from app.ml.predict import predict_fixture, save_predictions

    async with AsyncSessionLocal() as db:
        cutoff = datetime.utcnow() + timedelta(days=7)
        result = await db.execute(
            select(Fixture).where(
                Fixture.status == "SCHEDULED",
                Fixture.match_date <= cutoff,
            )
        )
        fixtures = result.scalars().all()
        log.info(f"Running predictions for {len(fixtures)} fixtures")
        for f in fixtures:
            try:
                preds = await predict_fixture(db, f.id)
                await save_predictions(db, f.id, preds)
            except Exception as e:
                log.error(f"prediction fixture {f.id} failed: {e}")


async def job_update_results():
    from app.collectors import football_data, api_football
    async with AsyncSessionLocal() as db:
        for code in ALL_FD_LEAGUES:
            try:
                await football_data.fetch_results(db, code, settings.SEASON)
            except Exception as e:
                log.error(f"results [{code}] failed: {e}")
        for code in ALL_APF_LEAGUES:
            try:
                await api_football.fetch_results(db, code, int(settings.SEASON))
            except Exception as e:
                log.error(f"results [{code}] failed: {e}")


def start_scheduler():
    scheduler = AsyncIOScheduler()
    scheduler.add_job(job_fetch_fixtures, "cron", day_of_week="mon", hour=6)
    scheduler.add_job(job_fetch_odds, "cron", day_of_week="mon", hour=7)
    scheduler.add_job(job_run_predictions, "cron", day_of_week="mon", hour=8)
    scheduler.add_job(job_update_results, "cron", hour=2)
    scheduler.start()
    return scheduler
