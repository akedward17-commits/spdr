from datetime import datetime, timedelta, time
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.db.database import get_db
from app.db.models import Fixture, League, Team
from app.ml.analysis import build_match_analysis

router = APIRouter()


@router.get("/matchweek")
async def get_matchweek(
    days_ahead: int = Query(default=7, ge=1, le=60),
    league_code: str = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.utcnow()
    cutoff = now + timedelta(days=days_ahead)
    # Only ever show yesterday, today, and future fixtures — never ones already played.
    window_start = datetime.combine((now - timedelta(days=1)).date(), time.min)

    query = (
        select(Fixture)
        .options(
            selectinload(Fixture.home_team),
            selectinload(Fixture.away_team),
            selectinload(Fixture.league),
            selectinload(Fixture.odds),
            selectinload(Fixture.predictions),
        )
        .where(Fixture.match_date >= window_start, Fixture.match_date <= cutoff, Fixture.status == "SCHEDULED")
        .order_by(Fixture.match_date)
    )

    if league_code:
        query = query.join(League).where(League.code == league_code)

    result = await db.execute(query)
    fixtures = result.scalars().all()

    return [_serialize_fixture(f) for f in fixtures]


@router.get("/{fixture_id}")
async def get_fixture(fixture_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Fixture)
        .options(
            selectinload(Fixture.home_team),
            selectinload(Fixture.away_team),
            selectinload(Fixture.league),
            selectinload(Fixture.odds),
            selectinload(Fixture.predictions),
        )
        .where(Fixture.id == fixture_id)
    )
    fixture = result.scalar_one_or_none()
    if not fixture:
        raise HTTPException(status_code=404, detail="Fixture not found")
    return _serialize_fixture(fixture)


@router.get("/{fixture_id}/analysis")
async def get_fixture_analysis(fixture_id: int, db: AsyncSession = Depends(get_db)):
    analysis = await build_match_analysis(db, fixture_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Fixture not found or insufficient historical data")
    return analysis


def _serialize_fixture(f: Fixture) -> dict:
    best_odds = {}
    for o in f.odds:
        if o.market not in best_odds:
            best_odds[o.market] = {}
        if o.market == "1x2":
            best_odds[o.market] = {"home": o.home_odds, "draw": o.draw_odds, "away": o.away_odds, "bookmaker": o.bookmaker}
        elif o.market == "btts":
            best_odds[o.market] = {"yes": o.yes_odds, "no": o.no_odds, "bookmaker": o.bookmaker}
        elif o.market == "ou25":
            best_odds[o.market] = {"over": o.over_odds, "under": o.under_odds, "bookmaker": o.bookmaker}

    # Per market, keep the highest-EV prediction (the one worth showing / betting on)
    best_preds: dict = {}
    for p in f.predictions:
        existing = best_preds.get(p.market)
        if existing is None or (p.ev or 0) > (existing.get("ev") or 0):
            best_preds[p.market] = {
                "predicted_outcome": p.predicted_outcome,
                "probability": p.probability,
                "market_implied_prob": p.market_implied_prob,
                "ev": p.ev,
                "kelly_fraction": p.kelly_fraction,
                "explanation": p.explanation,
            }
    preds = best_preds

    return {
        "id": f.id,
        "league": f.league.name if f.league else None,
        "league_code": f.league.code if f.league else None,
        "home_team": f.home_team.name if f.home_team else None,
        "away_team": f.away_team.name if f.away_team else None,
        "match_date": f.match_date.isoformat(),
        "status": f.status,
        "home_score": f.home_score,
        "away_score": f.away_score,
        "odds": best_odds,
        "predictions": preds,
    }
