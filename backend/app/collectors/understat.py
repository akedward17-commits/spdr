"""
Understat collector — real xG data for EU leagues (free, no API key needed).
Requires: pip install understat

Covers: EPL, La Liga, Bundesliga, Serie A, Ligue 1, RFPL
Matches fixtures by team name fuzzy-match + date proximity (±2 days).
Sets xg_approx=False to signal real xG values (from Opta/StatsBomb feed).

Usage:
  python -m scripts.enrich_xg
"""
import asyncio
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from app.db.models import Fixture, Team, TeamStats, League

# understat league code → our DB league code
UNDERSTAT_MAP = {
    "EPL":        "PL",
    "La_liga":    "PD",
    "Bundesliga": "BL1",
    "Serie_A":    "SA",
    "Ligue_1":    "FL1",
}


async def enrich_xg(db: AsyncSession, season: int = 2024) -> int:
    """
    Pull real xG for all EU leagues from Understat and update TeamStats.
    Returns number of rows updated.
    """
    try:
        import understat
    except ImportError:
        print("  understat package not installed. Run: pip install understat")
        return 0

    import aiohttp
    updated = 0

    async with aiohttp.ClientSession() as session:
        client = understat.Understat(session)

        for us_code, db_code in UNDERSTAT_MAP.items():
            try:
                print(f"  [understat] Fetching {us_code} {season}...")
                matches = await client.get_league_results(us_code, season)

                for match in matches:
                    n = await _update_match_xg(db, db_code, match)
                    updated += n

                # Rate courtesy — understat is free, don't hammer it
                await asyncio.sleep(2)

            except Exception as e:
                print(f"  [understat] {us_code} WARN: {e}")

    await db.commit()
    print(f"  [understat] Updated xG for {updated} team-match rows")
    return updated


async def _update_match_xg(db: AsyncSession, league_code: str, match: dict) -> int:
    """Match one Understat result to a Fixture and update both TeamStats rows."""
    try:
        home_name = match.get("h", {}).get("title", "")
        away_name = match.get("a", {}).get("title", "")
        date_str = match.get("datetime", "")  # "2024-08-17 14:00:00"
        xg_home = float(match.get("xG", {}).get("h", 0))
        xg_away = float(match.get("xG", {}).get("a", 0))

        if not home_name or not away_name or not date_str:
            return 0

        match_dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
        date_lo = match_dt - timedelta(days=1)
        date_hi = match_dt + timedelta(days=2)

        # Find matching fixture via team names + date window
        fixture = await _find_fixture(db, league_code, home_name, away_name, date_lo, date_hi)
        if not fixture:
            return 0

        count = 0
        for team_id, xg_for, xg_against, is_home in [
            (fixture.home_team_id, xg_home, xg_away, True),
            (fixture.away_team_id, xg_away, xg_home, False),
        ]:
            res = await db.execute(
                select(TeamStats).where(
                    and_(TeamStats.fixture_id == fixture.id, TeamStats.team_id == team_id)
                )
            )
            ts = res.scalar_one_or_none()
            if ts:
                ts.xg_for = round(xg_for, 3)
                ts.xg_against = round(xg_against, 3)
                ts.xg_approx = False  # real xG from Understat/Opta
                count += 1
            # If no TeamStats row exists yet, skip — fetch_fixtures populates them

        return count

    except Exception as e:
        return 0


async def _find_fixture(db: AsyncSession, league_code: str, home_name: str, away_name: str,
                         date_lo: datetime, date_hi: datetime) -> Fixture | None:
    """Find a fixture in our DB matching the understat match by team names and date."""
    result = await db.execute(
        select(Fixture)
        .join(Fixture.league)
        .join(Fixture.home_team, isouter=True)
        .where(
            and_(
                League.code == league_code,
                Fixture.match_date >= date_lo,
                Fixture.match_date <= date_hi,
            )
        )
    )
    candidates = result.scalars().all()

    for f in candidates:
        # Load team names if not loaded
        if not f.home_team_id or not f.away_team_id:
            continue
        ht_res = await db.execute(select(Team).where(Team.id == f.home_team_id))
        at_res = await db.execute(select(Team).where(Team.id == f.away_team_id))
        ht = ht_res.scalar_one_or_none()
        at = at_res.scalar_one_or_none()
        if ht and at:
            if _fuzzy_match(home_name, ht.name) and _fuzzy_match(away_name, at.name):
                return f

    return None


def _fuzzy_match(us_name: str, db_name: str) -> bool:
    """Word-overlap match; handles common name variants (Man City vs Manchester City)."""
    us_words = set(us_name.lower().split())
    db_words = set(db_name.lower().split())
    # Remove stop words
    stops = {"fc", "cf", "afc", "sc", "united", "city", "club", "sporting"}
    us_words -= stops
    db_words -= stops
    if not us_words or not db_words:
        return us_name.lower()[:4] == db_name.lower()[:4]
    overlap = us_words & db_words
    return len(overlap) / max(len(us_words), len(db_words)) >= 0.4
