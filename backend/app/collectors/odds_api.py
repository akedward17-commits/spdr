"""
Collector for The Odds API — pre-match odds across multiple bookmakers.
Docs: https://the-odds-api.com/lol/sports-odds-api/
"""
import httpx
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.config import settings
from app.db.models import Fixture, Odds

BASE_URL = "https://api.the-odds-api.com/v4"

# Maps our league codes to The Odds API sport keys
SPORT_MAP = {
    "PL":  "soccer_epl",
    "PD":  "soccer_spain_la_liga",
    "SA":  "soccer_italy_serie_a",
    "BL1": "soccer_germany_bundesliga",
    "FL1": "soccer_france_ligue_one",
    "CL":  "soccer_uefa_champs_league",
    "EL":  "soccer_uefa_europa_league",
    "SPL": "soccer_saudi_professional_league",
    "MLS": "soccer_usa_mls",
    "WC":  "soccer_fifa_world_cup",
}

MARKETS = {
    "1x2":  "h2h",
    "btts":  "btts",
    "ou25":  "totals",
}


async def fetch_odds_for_league(db: AsyncSession, league_code: str) -> int:
    sport_key = SPORT_MAP.get(league_code)
    if not sport_key:
        return 0

    count = 0
    async with httpx.AsyncClient(timeout=30) as client:
        for market_name, odds_market in MARKETS.items():
            params = {
                "apiKey": settings.ODDS_API_KEY,
                "regions": "uk,eu",
                "markets": odds_market,
                "oddsFormat": "decimal",
                "dateFormat": "iso",
            }
            url = f"{BASE_URL}/sports/{sport_key}/odds"
            resp = await client.get(url, params=params)
            if resp.status_code == 422:
                continue             # market not supported for this sport
            if resp.status_code >= 400:
                # Raise without exposing the request URL — it contains apiKey as a query param.
                raise RuntimeError(
                    f"Odds API error {resp.status_code} for sport={sport_key} market={odds_market}"
                )
            events = resp.json()

            for event in events:
                fixture = await _match_fixture(db, event)
                if not fixture:
                    continue
                for bookmaker in event.get("bookmakers", []):
                    for market in bookmaker.get("markets", []):
                        await _upsert_odds(db, fixture.id, bookmaker["key"], market_name, market.get("outcomes", []))
                        count += 1

    await db.commit()
    return count


async def _match_fixture(db: AsyncSession, event: dict) -> Fixture | None:
    """Try to match an Odds API event to a Fixture by team names + approximate date."""
    commence = datetime.fromisoformat(event["commence_time"].replace("Z", "+00:00")).replace(tzinfo=None)
    home_name = event.get("home_team", "").lower()
    away_name = event.get("away_team", "").lower()

    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Fixture)
        .options(selectinload(Fixture.home_team), selectinload(Fixture.away_team))
        .where(Fixture.status == "SCHEDULED")
    )
    fixtures = result.scalars().all()

    for f in fixtures:
        if not f.home_team or not f.away_team:
            continue
        h = f.home_team.name.lower()
        a = f.away_team.name.lower()
        date_close = abs((f.match_date - commence).total_seconds()) < 3600 * 6
        if date_close and (_fuzzy_match(h, home_name) and _fuzzy_match(a, away_name)):
            return f
    return None


def _fuzzy_match(a: str, b: str) -> bool:
    """Simple substring match — good enough for team name matching."""
    a_words = set(a.split())
    b_words = set(b.split())
    return len(a_words & b_words) >= 1


async def _upsert_odds(db: AsyncSession, fixture_id: int, bookmaker: str, market: str, outcomes: list):
    result = await db.execute(
        select(Odds).where(
            Odds.fixture_id == fixture_id,
            Odds.bookmaker == bookmaker,
            Odds.market == market,
        )
    )
    odds = result.scalar_one_or_none()
    if not odds:
        odds = Odds(fixture_id=fixture_id, bookmaker=bookmaker, market=market)
        db.add(odds)

    odds.fetched_at = datetime.utcnow()

    if market == "1x2":
        for o in outcomes:
            name = o["name"].lower()
            if name == "home":
                odds.home_odds = o["price"]
            elif name == "draw":
                odds.draw_odds = o["price"]
            elif name == "away":
                odds.away_odds = o["price"]
    elif market == "btts":
        for o in outcomes:
            if o["name"].lower() == "yes":
                odds.yes_odds = o["price"]
            else:
                odds.no_odds = o["price"]
    elif market == "ou25":
        for o in outcomes:
            if o["name"].lower() == "over":
                odds.over_odds = o["price"]
            else:
                odds.under_odds = o["price"]
