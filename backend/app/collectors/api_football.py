"""
Collector for API-Football (RapidAPI) — used for Saudi Pro League + MLS.
Docs: https://rapidapi.com/api-sports/api/api-football
"""
import httpx
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.config import settings
from app.db.models import League, Team, Fixture

BASE_URL = "https://api-football-v1.p.rapidapi.com/v3"

# Our league code → API-Football league ID
LEAGUE_IDS = {
    "SPL": 307,   # Saudi Professional League
    "MLS": 253,   # MLS
}


def _headers() -> dict:
    return {
        "X-RapidAPI-Key": settings.API_FOOTBALL_KEY,
        "X-RapidAPI-Host": "api-football-v1.p.rapidapi.com",
    }


async def fetch_fixtures(db: AsyncSession, league_code: str, season: int) -> int:
    league_id = LEAGUE_IDS.get(league_code)
    if not league_id:
        return 0

    async with httpx.AsyncClient(timeout=20) as client:
        url = f"{BASE_URL}/fixtures"
        params = {"league": league_id, "season": season, "status": "NS"}   # NS = Not Started
        resp = await client.get(url, headers=_headers(), params=params)
        resp.raise_for_status()
        data = resp.json()

    league = await _ensure_league(db, league_code, league_id, data)
    count = 0

    for item in data.get("response", []):
        fix = item.get("fixture", {})
        teams = item.get("teams", {})

        home = await _ensure_team(db, teams.get("home", {}), league.id)
        away = await _ensure_team(db, teams.get("away", {}), league.id)

        ext_id = f"apif_{fix['id']}"
        result = await db.execute(select(Fixture).where(Fixture.external_id == ext_id))
        fixture = result.scalar_one_or_none()

        match_date = datetime.fromtimestamp(fix["timestamp"])

        if not fixture:
            fixture = Fixture(
                external_id=ext_id,
                league_id=league.id,
                home_team_id=home.id,
                away_team_id=away.id,
                match_date=match_date,
                season=str(season),
                status="SCHEDULED",
            )
            db.add(fixture)
            count += 1
        else:
            fixture.match_date = match_date

    await db.commit()
    return count


async def fetch_results(db: AsyncSession, league_code: str, season: int) -> int:
    league_id = LEAGUE_IDS.get(league_code)
    if not league_id:
        return 0

    async with httpx.AsyncClient(timeout=20) as client:
        url = f"{BASE_URL}/fixtures"
        params = {"league": league_id, "season": season, "status": "FT"}
        resp = await client.get(url, headers=_headers(), params=params)
        resp.raise_for_status()
        data = resp.json()

    count = 0
    for item in data.get("response", []):
        fix = item.get("fixture", {})
        goals = item.get("goals", {})
        ext_id = f"apif_{fix['id']}"

        result = await db.execute(select(Fixture).where(Fixture.external_id == ext_id))
        fixture = result.scalar_one_or_none()
        if not fixture:
            continue

        fixture.home_score = goals.get("home")
        fixture.away_score = goals.get("away")
        fixture.status = "FINISHED"
        count += 1

    await db.commit()
    return count


async def _ensure_league(db: AsyncSession, code: str, league_id: int, data: dict) -> League:
    result = await db.execute(select(League).where(League.code == code))
    league = result.scalar_one_or_none()
    if not league:
        name = code
        if data.get("response"):
            name = data["response"][0].get("league", {}).get("name", code)
        league = League(
            name=name,
            code=code,
            source="api_football",
            external_id=str(league_id),
        )
        db.add(league)
        await db.flush()
    return league


async def _ensure_team(db: AsyncSession, team_data: dict, league_id: int) -> Team:
    ext_id = f"apif_{team_data.get('id', '')}"
    result = await db.execute(select(Team).where(Team.external_id == ext_id))
    team = result.scalar_one_or_none()
    if not team:
        team = Team(
            name=team_data.get("name", "Unknown"),
            league_id=league_id,
            external_id=ext_id,
        )
        db.add(team)
        await db.flush()
    return team
