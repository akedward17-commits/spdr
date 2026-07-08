"""
Feature engineering for a single fixture.
All features are computed from historical results already in the DB — no look-ahead.
xG features use approximated values when real xG is unavailable.
"""
import pandas as pd
import numpy as np
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload
from app.db.models import Fixture, Team, League, TeamStats

FORM_WINDOW = 6        # club league rolling window
INTL_FORM_WINDOW = 10  # wider window for national teams (fewer games per year)

FEATURE_COLS = [
    # Home team rolling form
    "home_form_wins", "home_form_draws", "home_form_losses",
    "home_form_gf_avg", "home_form_ga_avg", "home_form_gd_avg",
    "home_form_clean_sheet_rate", "home_form_btts_rate", "home_form_over25_rate",
    # Home xG form (approximated from shots or goals)
    "home_form_xg_for_avg", "home_form_xg_against_avg", "home_form_xg_diff_avg",
    # Away team rolling form
    "away_form_wins", "away_form_draws", "away_form_losses",
    "away_form_gf_avg", "away_form_ga_avg", "away_form_gd_avg",
    "away_form_clean_sheet_rate", "away_form_btts_rate", "away_form_over25_rate",
    # Away xG form
    "away_form_xg_for_avg", "away_form_xg_against_avg", "away_form_xg_diff_avg",
    # Head-to-head
    "h2h_home_win_rate", "h2h_draw_rate", "h2h_away_win_rate",
    "h2h_avg_goals", "h2h_n",
    # FIFA ranking differential (WC only — 0 for club fixtures)
    "ranking_diff",
]


async def build_fixture_features(db: AsyncSession, fixture_id: int) -> dict | None:
    """Return a flat feature dict for one fixture, or None if insufficient history."""
    result = await db.execute(
        select(Fixture)
        .options(
            selectinload(Fixture.home_team),
            selectinload(Fixture.away_team),
            selectinload(Fixture.league),
        )
        .where(Fixture.id == fixture_id)
    )
    fixture = result.scalar_one_or_none()
    if not fixture:
        return None

    # Use wider window for international competitions
    is_intl = fixture.league.is_international if fixture.league else False
    window = INTL_FORM_WINDOW if is_intl else FORM_WINDOW

    home_feats = await _team_features(db, fixture.home_team_id, fixture.match_date, window=window)
    away_feats = await _team_features(db, fixture.away_team_id, fixture.match_date, window=window)
    h2h_feats = await _h2h_features(db, fixture.home_team_id, fixture.away_team_id, fixture.match_date)

    if home_feats is None or away_feats is None:
        return None

    features: dict = {}
    for k, v in home_feats.items():
        features[f"home_{k}"] = v
    for k, v in away_feats.items():
        features[f"away_{k}"] = v
    features.update(h2h_feats)

    # FIFA ranking diff: lower rank number = better team
    # Positive = home team ranked higher number (worse), negative = home team better
    home_rank = fixture.home_team.fifa_ranking if fixture.home_team and fixture.home_team.fifa_ranking else 0
    away_rank = fixture.away_team.fifa_ranking if fixture.away_team and fixture.away_team.fifa_ranking else 0
    features["ranking_diff"] = float(home_rank - away_rank)  # 0 for club games

    return features


async def _team_features(db: AsyncSession, team_id: int, before: datetime, window: int = FORM_WINDOW) -> dict | None:
    """Rolling stats for a team from their last `window` completed matches, including xG."""
    result = await db.execute(
        select(Fixture)
        .where(
            and_(
                or_(Fixture.home_team_id == team_id, Fixture.away_team_id == team_id),
                Fixture.status == "FINISHED",
                Fixture.match_date < before,
                Fixture.home_score.is_not(None),
            )
        )
        .order_by(Fixture.match_date.desc())
        .limit(window)
    )
    matches = result.scalars().all()

    if len(matches) < 3:
        return None

    # Batch-fetch TeamStats for all these fixtures for this team
    fixture_ids = [m.id for m in matches]
    stats_result = await db.execute(
        select(TeamStats).where(
            and_(TeamStats.fixture_id.in_(fixture_ids), TeamStats.team_id == team_id)
        )
    )
    stats_by_fixture: dict[int, TeamStats] = {ts.fixture_id: ts for ts in stats_result.scalars().all()}

    gf, ga, wins, draws, losses, clean_sheets = [], [], [], [], [], []
    xg_for_list, xg_against_list = [], []

    for m in matches:
        at_home = m.home_team_id == team_id
        scored = m.home_score if at_home else m.away_score
        conceded = m.away_score if at_home else m.home_score

        if scored is None or conceded is None:
            continue

        gf.append(scored)
        ga.append(conceded)

        if scored > conceded:
            wins.append(1); draws.append(0); losses.append(0)
        elif scored == conceded:
            wins.append(0); draws.append(1); losses.append(0)
        else:
            wins.append(0); draws.append(0); losses.append(1)

        clean_sheets.append(1 if conceded == 0 else 0)

        # xG — use real/approx from TeamStats if available, else fall back to goals
        ts = stats_by_fixture.get(m.id)
        if ts and ts.xg_for is not None:
            xg_for_list.append(ts.xg_for)
            xg_against_list.append(ts.xg_against if ts.xg_against is not None else float(conceded))
        else:
            xg_for_list.append(float(scored))
            xg_against_list.append(float(conceded))

    n = len(gf)
    if n == 0:
        return None

    xg_for_avg = float(np.mean(xg_for_list)) if xg_for_list else float(np.mean(gf))
    xg_against_avg = float(np.mean(xg_against_list)) if xg_against_list else float(np.mean(ga))

    return {
        "form_wins": sum(wins) / n,
        "form_draws": sum(draws) / n,
        "form_losses": sum(losses) / n,
        "form_gf_avg": float(np.mean(gf)),
        "form_ga_avg": float(np.mean(ga)),
        "form_gd_avg": float(np.mean(gf)) - float(np.mean(ga)),
        "form_clean_sheet_rate": sum(clean_sheets) / n,
        "form_btts_rate": sum(1 for g, c in zip(gf, ga) if g > 0 and c > 0) / n,
        "form_over25_rate": sum(1 for g, c in zip(gf, ga) if g + c > 2) / n,
        "form_xg_for_avg": xg_for_avg,
        "form_xg_against_avg": xg_against_avg,
        "form_xg_diff_avg": xg_for_avg - xg_against_avg,
    }


async def _h2h_features(db: AsyncSession, home_id: int, away_id: int, before: datetime) -> dict:
    """Head-to-head record between the two teams (last 5 meetings)."""
    result = await db.execute(
        select(Fixture)
        .where(
            and_(
                or_(
                    and_(Fixture.home_team_id == home_id, Fixture.away_team_id == away_id),
                    and_(Fixture.home_team_id == away_id, Fixture.away_team_id == home_id),
                ),
                Fixture.status == "FINISHED",
                Fixture.match_date < before,
            )
        )
        .order_by(Fixture.match_date.desc())
        .limit(5)
    )
    matches = result.scalars().all()

    if not matches:
        return {
            "h2h_home_win_rate": 0.5, "h2h_draw_rate": 0.2,
            "h2h_away_win_rate": 0.3, "h2h_avg_goals": 2.5, "h2h_n": 0,
        }

    home_wins, draws, away_wins, total_goals = 0, 0, 0, []
    for m in matches:
        if m.home_score is None:
            continue
        total_goals.append(m.home_score + m.away_score)
        nominal_home = m.home_team_id == home_id
        hs, as_ = (m.home_score, m.away_score) if nominal_home else (m.away_score, m.home_score)
        if hs > as_:
            home_wins += 1
        elif hs == as_:
            draws += 1
        else:
            away_wins += 1

    n = len(total_goals)
    return {
        "h2h_home_win_rate": home_wins / n if n else 0.5,
        "h2h_draw_rate": draws / n if n else 0.2,
        "h2h_away_win_rate": away_wins / n if n else 0.3,
        "h2h_avg_goals": float(np.mean(total_goals)) if total_goals else 2.5,
        "h2h_n": n,
    }


async def build_dataset(db: AsyncSession, league_id: int | None = None) -> pd.DataFrame:
    """Build a full training dataframe from all FINISHED fixtures."""
    query = select(Fixture).where(Fixture.status == "FINISHED", Fixture.home_score.is_not(None))
    if league_id:
        query = query.where(Fixture.league_id == league_id)
    result = await db.execute(query)
    fixtures = result.scalars().all()

    rows = []
    for f in fixtures:
        feats = await build_fixture_features(db, f.id)
        if feats is None:
            continue

        hs, as_ = f.home_score, f.away_score
        feats["label_1x2"] = "H" if hs > as_ else ("D" if hs == as_ else "A")
        feats["label_btts"] = int(hs > 0 and as_ > 0)
        feats["label_ou25"] = int(hs + as_ > 2)
        feats["fixture_id"] = f.id
        rows.append(feats)

    return pd.DataFrame(rows)
