from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import get_db
from app.db.models import Bankroll, Bet

router = APIRouter()


class BankrollUpdate(BaseModel):
    amount: float
    note: str = ""


class BetCreate(BaseModel):
    prediction_id: int
    stake: float
    odds_taken: float
    notes: str = ""


class BetSettle(BaseModel):
    outcome: str   # win | loss | void


@router.get("/")
async def get_bankroll(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Bankroll).order_by(Bankroll.updated_at.desc()).limit(1))
    b = result.scalar_one_or_none()
    return {"amount": b.amount if b else 0.0, "updated_at": b.updated_at.isoformat() if b else None}


@router.post("/")
async def update_bankroll(payload: BankrollUpdate, db: AsyncSession = Depends(get_db)):
    entry = Bankroll(amount=payload.amount, note=payload.note)
    db.add(entry)
    await db.commit()
    return {"amount": entry.amount}


@router.post("/bets")
async def place_bet(payload: BetCreate, db: AsyncSession = Depends(get_db)):
    bet = Bet(
        prediction_id=payload.prediction_id,
        stake=payload.stake,
        odds_taken=payload.odds_taken,
        outcome="pending",
        notes=payload.notes,
    )
    db.add(bet)
    await db.commit()
    await db.refresh(bet)
    return {"id": bet.id, "stake": bet.stake, "odds": bet.odds_taken, "outcome": bet.outcome}


@router.patch("/bets/{bet_id}/settle")
async def settle_bet(bet_id: int, payload: BetSettle, db: AsyncSession = Depends(get_db)):
    from datetime import datetime
    result = await db.execute(select(Bet).where(Bet.id == bet_id))
    bet = result.scalar_one_or_none()
    if not bet:
        raise HTTPException(status_code=404, detail="Bet not found")

    bet.outcome = payload.outcome
    bet.settled_at = datetime.utcnow()
    if payload.outcome == "win":
        bet.profit_loss = round(bet.stake * (bet.odds_taken - 1), 2)
    elif payload.outcome == "loss":
        bet.profit_loss = -bet.stake
    else:
        bet.profit_loss = 0.0

    await db.commit()
    return {"id": bet.id, "outcome": bet.outcome, "profit_loss": bet.profit_loss}


@router.get("/bets")
async def list_bets(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Bet).order_by(Bet.placed_at.desc()))
    bets = result.scalars().all()
    return [
        {
            "id": b.id,
            "prediction_id": b.prediction_id,
            "stake": b.stake,
            "odds_taken": b.odds_taken,
            "outcome": b.outcome,
            "profit_loss": b.profit_loss,
            "placed_at": b.placed_at.isoformat(),
        }
        for b in bets
    ]
