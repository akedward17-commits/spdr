from datetime import datetime, timedelta, time
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.db.database import get_db
from app.db.models import Prediction, Fixture

router = APIRouter()


@router.get("/fixture/{fixture_id}")
async def get_predictions_for_fixture(fixture_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Prediction)
        .where(Prediction.fixture_id == fixture_id)
        .order_by(Prediction.ev.desc())
    )
    preds = result.scalars().all()
    return [
        {
            "id": p.id,
            "market": p.market,
            "predicted_outcome": p.predicted_outcome,
            "probability": p.probability,
            "market_implied_prob": p.market_implied_prob,
            "ev": p.ev,
            "kelly_fraction": p.kelly_fraction,
            "explanation": p.explanation,
            "created_at": p.created_at.isoformat(),
        }
        for p in preds
    ]


@router.get("/top")
async def get_top_predictions(
    min_ev: float = 0.05,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    # Only ever show yesterday, today, and future fixtures — never ones already played.
    window_start = datetime.combine((datetime.utcnow() - timedelta(days=1)).date(), time.min)

    result = await db.execute(
        select(Prediction)
        .join(Fixture, Prediction.fixture_id == Fixture.id)
        .options(selectinload(Prediction.fixture).selectinload(Fixture.home_team),
                 selectinload(Prediction.fixture).selectinload(Fixture.away_team),
                 selectinload(Prediction.fixture).selectinload(Fixture.league))
        .where(
            Prediction.ev >= min_ev,
            Fixture.match_date >= window_start,
            Fixture.status == "SCHEDULED",
        )
        .order_by(Prediction.ev.desc())
        .limit(limit)
    )
    preds = result.scalars().all()
    return [
        {
            "id": p.id,
            "fixture_id": p.fixture_id,
            "fixture": f"{p.fixture.home_team.name} vs {p.fixture.away_team.name}" if p.fixture else None,
            "league": p.fixture.league.name if p.fixture and p.fixture.league else None,
            "match_date": p.fixture.match_date.isoformat() if p.fixture else None,
            "market": p.market,
            "predicted_outcome": p.predicted_outcome,
            "probability": p.probability,
            "ev": p.ev,
            "kelly_fraction": p.kelly_fraction,
            "explanation": p.explanation,
        }
        for p in preds
    ]
