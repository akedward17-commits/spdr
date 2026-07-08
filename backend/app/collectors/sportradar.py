"""
Sportradar collector — high-quality match event data (shots, xG, passes, pressures).
Sign up for a 30-day free trial at: https://developer.sportradar.com
Select: Soccer → Global Soccer v4

After signup, set in .env:
  SPORTRADAR_API_KEY=your_trial_key_here

The free trial gives access to:
  - Live + historical match timelines (shot events with coordinates)
  - Team statistics per match (xG, shots on target, possession)
  - Tournament standings and schedules

xG NOTE: Sportradar provides real xG from their own model (not approximated).
When available, we store xg_approx=False to supersede the approximated values.
"""
import asyncio
import httpx
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.db.models import Fixture, TeamStats, League

BASE_URL = "https://api.sportradar.us/soccer/trial/v4/en"
RATE_LIMIT_DELAY = 2  # trial tier allows ~1 req/sec

# Sportradar tournament IDs for our supported leagues
# Get full list from: GET /tournaments.json
TOURNAMENT_IDS: dict[str, str] = {
    "PL":  "sr:tournament:17",
    "PD":  "sr:tournament:8",
    "SA":  "sr:tournament:23",
    "BL1": "sr:tournament:35",
    "FL1": "sr:tournament:34",
    "CL":  "sr:simple_tournament:7",
    "WC":  "sr:simple_tournament:2",  # FIFA World Cup
}


async def _get(client: httpx.AsyncClient, path: str, api_key: str) -> dict:
    await asyncio.sleep(RATE_LIMIT_DELAY)
    resp = await client.get(
        f"{BASE_URL}/{path}",
        params={"api_key": api_key},
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


async def fetch_match_xg(db: AsyncSession, fixture_external_id: str, api_key: str) -> bool:
    """
    Fetch Sportradar match statistics (including real xG) for one fixture.
    Updates TeamStats with xg_approx=False (real values from Sportradar model).
    Returns True if xG data was found and saved.
    """
    result = await db.execute(select(Fixture).where(Fixture.external_id == fixture_external_id))
    fixture = result.scalar_one_or_none()
    if not fixture:
        return False

    # Sportradar match ID needs to come from their schedule API — store it in
    # TeamStats or a separate field. For now, derive from external_id if prefixed.
    # Pattern: if we stored "sr:match:XXXXXX" as external_id, strip prefix.
    sr_match_id = fixture_external_id
    if not sr_match_id.startswith("sr:match:"):
        # No Sportradar ID mapped yet — requires schedule sync first
        return False

    async with httpx.AsyncClient() as client:
        try:
            data = await _get(client, f"matches/{sr_match_id}/statistics.json", api_key)
        except httpx.HTTPStatusError:
            return False

    return await _parse_and_save_stats(db, fixture, data)


async def fetch_tournament_results(db: AsyncSession, league_code: str, season_id: str, api_key: str) -> int:
    """
    Fetch all results for a Sportradar tournament/season and enrich xG in TeamStats.
    season_id format: "sr:season:XXXXXX" — get from tournament seasons endpoint.
    Returns count of TeamStats rows enriched.
    """
    tid = TOURNAMENT_IDS.get(league_code)
    if not tid:
        print(f"  [sportradar] No tournament ID configured for {league_code}")
        return 0

    async with httpx.AsyncClient() as client:
        try:
            data = await _get(client, f"tournaments/{tid}/seasons.json", api_key)
        except Exception as e:
            print(f"  [sportradar] {league_code} seasons error: {e}")
            return 0

        # Find the right season
        seasons = data.get("seasons", [])
        target = next((s for s in seasons if s.get("id") == season_id), None)
        if not target and seasons:
            target = seasons[0]  # use latest
        if not target:
            return 0

        sid = target["id"]
        try:
            results_data = await _get(client, f"tournaments/{tid}/seasons/{sid}/results.json", api_key)
        except Exception as e:
            print(f"  [sportradar] {league_code} results error: {e}")
            return 0

    count = 0
    for sport_event_result in results_data.get("results", []):
        sport_event = sport_event_result.get("sport_event", {})
        statistics = sport_event_result.get("statistics", {})
        if not statistics:
            continue

        sr_match_id = sport_event.get("id", "")
        result = await db.execute(select(Fixture).where(Fixture.external_id == sr_match_id))
        fixture = result.scalar_one_or_none()
        if not fixture:
            continue

        saved = await _parse_and_save_stats(db, fixture, {"statistics": statistics})
        if saved:
            count += 2  # home + away stats

    await db.commit()
    return count


async def _parse_and_save_stats(db: AsyncSession, fixture: Fixture, data: dict) -> bool:
    """Parse Sportradar statistics response and update TeamStats rows."""
    stats = data.get("statistics", {})
    totals = stats.get("totals", {})
    if not totals:
        return False

    home_stats = {}
    away_stats = {}
    for team_stat in totals.get("competitors", []):
        qualifier = team_stat.get("qualifier", "")
        team_stats_dict = {s["type"]: s["value"] for s in team_stat.get("statistics", [])}
        if qualifier == "home":
            home_stats = team_stats_dict
        elif qualifier == "away":
            away_stats = team_stats_dict

    if not home_stats and not away_stats:
        return False

    def _float(d: dict, key: str, alt_key: str = "") -> float | None:
        v = d.get(key) or d.get(alt_key)
        return float(v) if v is not None else None

    for team_id, sd, is_home, opp_sd in [
        (fixture.home_team_id, home_stats, True, away_stats),
        (fixture.away_team_id, away_stats, False, home_stats),
    ]:
        res = await db.execute(
            select(TeamStats).where(
                and_(TeamStats.fixture_id == fixture.id, TeamStats.team_id == team_id)
            )
        )
        ts = res.scalar_one_or_none()
        if not ts:
            continue

        xg_for = _float(sd, "expected_goals", "xg")
        xg_against = _float(opp_sd, "expected_goals", "xg")

        if xg_for is not None:
            ts.xg_for = round(xg_for, 3)
            ts.xg_against = round(xg_against, 3) if xg_against is not None else ts.xg_against
            ts.xg_approx = False  # real Sportradar xG

        shots = _float(sd, "shots_total")
        sot = _float(sd, "shots_on_target")
        if shots is not None:
            ts.shots = int(shots)
        if sot is not None:
            ts.shots_on_target = int(sot)

        poss = _float(sd, "ball_possession")
        if poss is not None:
            ts.possession = poss

    return True
