"""
Collector for football-data.org — top 5 EU leagues, UCL/UEL, and FIFA World Cup.
Free tier: 10 req/min — 12s delay between calls keeps us safe.
xG approximation formula (when real xG unavailable):
    xG = shots_on_target * 0.35 + (shots - shots_on_target) * 0.05
This matches empirical shot-conversion rates across top leagues.
"""
import asyncio
import httpx
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.config import settings
from app.db.models import League, Team, Fixture, TeamStats

BASE_URL = "https://api.football-data.org/v4"
RATE_LIMIT_DELAY = 12

# competition code → human name, international flag
COMPETITION_META = {
    "PL":  ("Premier League",        False),
    "PD":  ("La Liga",               False),
    "SA":  ("Serie A",               False),
    "BL1": ("Bundesliga",            False),
    "FL1": ("Ligue 1",               False),
    "CL":  ("UEFA Champions League", False),
    "EL":  ("UEFA Europa League",    False),
    "WC":  ("FIFA World Cup",        True),
}

# Stage label mapping from football-data.org stage strings
STAGE_MAP = {
    "GROUP_STAGE": "GROUP_STAGE",
    "LAST_16":     "ROUND_OF_16",
    "QUARTER_FINALS": "QF",
    "SEMI_FINALS": "SF",
    "THIRD_PLACE": "3RD",
    "FINAL":       "FINAL",
}


def _headers() -> dict:
    return {"X-Auth-Token": settings.FOOTBALL_DATA_API_KEY}


def _approx_xg(shots: int | None, shots_on_target: int | None, goals: int) -> float:
    """Approximate xG from shots data. Falls back to goals if shots unavailable."""
    if shots_on_target is not None and shots is not None and shots > 0:
        off_target = max(0, shots - shots_on_target)
        return round(shots_on_target * 0.35 + off_target * 0.05, 3)
    # No shot data — use goals as a lower-bound proxy
    return float(goals) if goals is not None else 0.0


async def fetch_fixtures(db: AsyncSession, league_code: str, season: str) -> int:
    """Fetch all matches for a league/season and upsert. Returns count inserted/updated."""
    await asyncio.sleep(RATE_LIMIT_DELAY)
    meta = COMPETITION_META.get(league_code, (league_code, False))

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            f"{BASE_URL}/competitions/{league_code}/matches",
            headers=_headers(),
            params={"season": season},
        )
        resp.raise_for_status()
        data = resp.json()

    league = await _ensure_league(db, league_code, data.get("competition", {}), meta[1])
    count = 0

    for match in data.get("matches", []):
        # Skip fixtures where teams aren't decided yet (WC QF/SF/Final TBD slots)
        if not match.get("homeTeam", {}).get("name") or not match.get("awayTeam", {}).get("name"):
            continue

        home = await _ensure_team(db, match["homeTeam"], league.id, meta[1])
        away = await _ensure_team(db, match["awayTeam"], league.id, meta[1])

        ext_id = str(match["id"])
        result = await db.execute(select(Fixture).where(Fixture.external_id == ext_id))
        fixture = result.scalar_one_or_none()

        match_date = datetime.fromisoformat(match["utcDate"].replace("Z", "+00:00")).replace(tzinfo=None)
        api_status = match.get("status", "SCHEDULED")
        db_status = "FINISHED" if api_status == "FINISHED" else "SCHEDULED"
        stage = STAGE_MAP.get(match.get("stage", ""), match.get("stage", ""))

        if not fixture:
            fixture = Fixture(
                external_id=ext_id,
                league_id=league.id,
                home_team_id=home.id,
                away_team_id=away.id,
                match_date=match_date,
                season=season,
                matchday=match.get("matchday"),
                stage=stage,
                status=db_status,
            )
            db.add(fixture)
            count += 1
        else:
            fixture.match_date = match_date
            fixture.status = db_status
            fixture.stage = stage

        if db_status == "FINISHED":
            score = match.get("score", {}).get("fullTime", {})
            hs = score.get("home")
            as_ = score.get("away")
            if hs is not None:
                fixture.home_score = hs
                fixture.away_score = as_
                # Write basic TeamStats rows (goals only — no shots at this endpoint)
                await _upsert_basic_stats(db, fixture, home.id, away.id, hs, as_)

    await db.commit()
    return count


async def fetch_match_stats(db: AsyncSession, fixture_external_id: str) -> bool:
    """
    Fetch per-match stats (shots, possession) from /matches/{id}.
    Updates TeamStats with real shots data and recalculates xG approximation.
    Returns True if stats were found and saved.
    """
    await asyncio.sleep(RATE_LIMIT_DELAY)
    match_id = fixture_external_id.replace("apif_", "")

    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(f"{BASE_URL}/matches/{match_id}", headers=_headers())
        if resp.status_code != 200:
            return False
        data = resp.json()

    result = await db.execute(select(Fixture).where(Fixture.external_id == fixture_external_id))
    fixture = result.scalar_one_or_none()
    if not fixture:
        return False

    # football-data.org /matches/{id} may include referees and odds but not detailed stats
    # on the free tier — we get what we can and approximate the rest
    match_stats = data.get("statistics", [])
    home_shots = away_shots = home_sot = away_sot = None
    home_poss = away_poss = None

    for stat in match_stats:
        label = stat.get("type", "").lower()
        if "shot" in label and "target" not in label:
            home_shots = stat.get("home")
            away_shots = stat.get("away")
        elif "shot" in label and "target" in label:
            home_sot = stat.get("home")
            away_sot = stat.get("away")
        elif "possession" in label:
            home_poss = stat.get("home")
            away_poss = stat.get("away")

    if home_shots is None and home_sot is None:
        return False   # no stat data on free tier for this match

    # Update home team stats
    res_h = await db.execute(
        select(TeamStats).where(
            TeamStats.fixture_id == fixture.id,
            TeamStats.is_home == True
        )
    )
    ts_home = res_h.scalar_one_or_none()
    if ts_home:
        ts_home.shots = home_shots
        ts_home.shots_on_target = home_sot
        ts_home.possession = home_poss
        ts_home.xg_for = _approx_xg(home_shots, home_sot, ts_home.goals_scored or 0)
        ts_home.xg_against = _approx_xg(away_shots, away_sot, ts_home.goals_conceded or 0)
        ts_home.xg_approx = True

    # Update away team stats
    res_a = await db.execute(
        select(TeamStats).where(
            TeamStats.fixture_id == fixture.id,
            TeamStats.is_home == False
        )
    )
    ts_away = res_a.scalar_one_or_none()
    if ts_away:
        ts_away.shots = away_shots
        ts_away.shots_on_target = away_sot
        ts_away.possession = away_poss
        ts_away.xg_for = _approx_xg(away_shots, away_sot, ts_away.goals_scored or 0)
        ts_away.xg_against = _approx_xg(home_shots, home_sot, ts_away.goals_conceded or 0)
        ts_away.xg_approx = True

    await db.commit()
    return True


async def fetch_results(db: AsyncSession, league_code: str, season: str) -> int:
    """Fetch finished matches and update scores."""
    await asyncio.sleep(RATE_LIMIT_DELAY)
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(
            f"{BASE_URL}/competitions/{league_code}/matches",
            headers=_headers(),
            params={"season": season, "status": "FINISHED"},
        )
        resp.raise_for_status()
        data = resp.json()

    count = 0
    for match in data.get("matches", []):
        ext_id = str(match["id"])
        result = await db.execute(select(Fixture).where(Fixture.external_id == ext_id))
        fixture = result.scalar_one_or_none()
        if not fixture:
            continue

        score = match.get("score", {}).get("fullTime", {})
        hs = score.get("home")
        as_ = score.get("away")
        if hs is not None:
            fixture.home_score = hs
            fixture.away_score = as_
            fixture.status = "FINISHED"

            result_home = await db.execute(select(TeamStats).where(
                TeamStats.fixture_id == fixture.id, TeamStats.is_home == True
            ))
            if not result_home.scalar_one_or_none():
                await _upsert_basic_stats(db, fixture, fixture.home_team_id, fixture.away_team_id, hs, as_)
            count += 1

    await db.commit()
    return count


async def _upsert_basic_stats(db: AsyncSession, fixture: Fixture, home_id: int, away_id: int, hs: int, as_: int):
    """Write goal-based TeamStats rows with xG approximation from goals only."""
    for team_id, goals, conceded, is_home in [
        (home_id, hs, as_, True),
        (away_id, as_, hs, False),
    ]:
        res = await db.execute(select(TeamStats).where(
            TeamStats.fixture_id == fixture.id, TeamStats.team_id == team_id
        ))
        ts = res.scalar_one_or_none()
        xg = _approx_xg(None, None, goals)

        if not ts:
            ts = TeamStats(
                fixture_id=fixture.id,
                team_id=team_id,
                is_home=is_home,
                goals_scored=goals,
                goals_conceded=conceded,
                xg_for=xg,
                xg_against=_approx_xg(None, None, conceded),
                xg_approx=True,
            )
            db.add(ts)
        else:
            ts.goals_scored = goals
            ts.goals_conceded = conceded
            if ts.xg_for is None:
                ts.xg_for = xg
            if ts.xg_against is None:
                ts.xg_against = _approx_xg(None, None, conceded)


async def _ensure_league(db: AsyncSession, code: str, competition: dict, is_international: bool) -> League:
    result = await db.execute(select(League).where(League.code == code))
    league = result.scalar_one_or_none()
    if not league:
        league = League(
            name=competition.get("name", code),
            code=code,
            country=competition.get("area", {}).get("name"),
            source="football_data",
            external_id=str(competition.get("id", "")),
            is_international=is_international,
        )
        db.add(league)
        await db.flush()
    return league


async def _ensure_team(db: AsyncSession, team_data: dict, league_id: int, is_national: bool) -> Team:
    ext_id = str(team_data.get("id", ""))
    result = await db.execute(select(Team).where(Team.external_id == ext_id))
    team = result.scalar_one_or_none()
    if not team:
        team = Team(
            name=team_data.get("name", "Unknown"),
            short_name=team_data.get("shortName"),
            league_id=league_id,
            external_id=ext_id,
            is_national=is_national,
        )
        db.add(team)
        await db.flush()
    return team
