from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import get_db
from app.db.models import League

router = APIRouter()


@router.get("/")
async def list_leagues(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(League).order_by(League.name))
    leagues = result.scalars().all()
    return [{"id": l.id, "name": l.name, "code": l.code, "country": l.country} for l in leagues]
