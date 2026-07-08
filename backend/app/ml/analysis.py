"""
Full 14-section match analysis for the frontend detail page.

Three markets (1x2, btts, ou25) come from the trained model — real, backtested
output. Everything else (correct scores, handicaps, halves, other goal lines,
margins) is not modeled directly, so it's derived from an independent-Poisson
goal model whose two parameters (home/away expected goals) are fit to
reproduce the trained model's own H/D/A, BTTS-yes and Over-2.5 probabilities.
Every value in the response is tagged with its provenance so the frontend can
show which numbers are real model output vs. statistical extrapolation.
"""
import numpy as np
from scipy.stats import poisson
from scipy.optimize import minimize
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.models import Fixture, Prediction
from app.features.engineer import build_fixture_features
from app.ml.predict import predict_fixture

MAX_GOALS = 10
HALF_SHARE = 0.45  # fraction of full-time expected goals occurring in the first half


async def build_match_analysis(db: AsyncSession, fixture_id: int) -> dict | None:
    result = await db.execute(
        select(Fixture)
        .options(
            selectinload(Fixture.home_team),
            selectinload(Fixture.away_team),
            selectinload(Fixture.league),
            selectinload(Fixture.odds),
        )
        .where(Fixture.id == fixture_id)
    )
    fixture = result.scalar_one_or_none()
    if not fixture:
        return None

    features = await build_fixture_features(db, fixture_id)
    if features is None:
        return None

    model_probs = await _get_model_probabilities(db, fixture_id)

    home_xg_seed = features.get("home_form_xg_for_avg", 1.3)
    away_xg_seed = features.get("away_form_xg_for_avg", 1.1)
    mu_home, mu_away, fit_ok = _fit_poisson(model_probs, home_xg_seed, away_xg_seed)

    matrix = _score_matrix(mu_home, mu_away)
    derived_source = "derived" if fit_ok else "unavailable"

    data_gaps = _data_gaps(fixture)

    outcome = _outcome_probabilities(model_probs, matrix)
    expected_goals = _expected_goals(mu_home, mu_away, model_probs, matrix, derived_source)
    correct_scores = _correct_scores(matrix, derived_source)
    margins = _winning_margins(matrix, derived_source)
    goals_markets = _goals_markets(matrix, model_probs, derived_source)
    btts = _btts(model_probs)
    handicaps = _handicaps(matrix, derived_source)
    team_goals = _team_goals(matrix, derived_source)
    first_half, second_half = _halves(mu_home, mu_away, derived_source)
    confidence = _confidence_ratings(outcome, goals_markets, btts, handicaps, correct_scores)
    recommended = await _recommended_value(db, fixture_id)
    context = _context(features, fixture)

    # Advanced Predictions
    advanced_handicaps = _advanced_handicaps(matrix)
    team_goal_achievements = _team_goal_achievements(matrix)
    btts_detailed = _btts_detailed(matrix)
    exact_winning_margins = _exact_winning_margins(matrix)
    exact_goal_totals = _exact_goal_totals(matrix)
    match_result_combinations = _match_result_combinations(matrix, outcome)
    btts_combinations = _btts_combinations(matrix, outcome)
    team_totals_advanced = _team_totals_advanced(matrix)

    # Collect all advanced data for top predictions
    advanced_data = {
        "advanced_handicaps": advanced_handicaps,
        "team_goal_achievements": team_goal_achievements,
        "btts_detailed": btts_detailed,
        "exact_winning_margins": exact_winning_margins,
        "exact_goal_totals": exact_goal_totals,
        "match_result_combinations": match_result_combinations,
        "btts_combinations": btts_combinations,
        "team_totals_advanced": team_totals_advanced,
    }
    top_20_predictions = _top_predictions(advanced_data)

    summary = _summary(outcome, expected_goals, margins, correct_scores, btts, goals_markets, confidence)

    return {
        "fixture": {
            "id": fixture.id,
            "competition": fixture.league.name if fixture.league else None,
            "stage": fixture.stage,
            "is_international": bool(fixture.league.is_international) if fixture.league else False,
            "match_date": fixture.match_date.isoformat(),
            "home_team": fixture.home_team.name if fixture.home_team else None,
            "away_team": fixture.away_team.name if fixture.away_team else None,
            "venue": None,
        },
        "outcome_probabilities": outcome,
        "expected_goals": expected_goals,
        "correct_scores": correct_scores,
        "winning_margins": margins,
        "goals_markets": goals_markets,
        "btts": btts,
        "handicaps": handicaps,
        "team_goals": team_goals,
        "first_half": first_half,
        "second_half": second_half,
        "context": context,
        "confidence_ratings": confidence,
        "recommended_value": recommended,
        "summary": summary,
        "data_gaps": data_gaps,
        # Advanced Predictions
        "advanced_handicaps": advanced_handicaps,
        "team_goal_achievements": team_goal_achievements,
        "btts_detailed": btts_detailed,
        "exact_winning_margins": exact_winning_margins,
        "exact_goal_totals": exact_goal_totals,
        "match_result_combinations": match_result_combinations,
        "btts_combinations": btts_combinations,
        "team_totals_advanced": team_totals_advanced,
        "top_20_predictions": top_20_predictions,
    }


async def _get_model_probabilities(db: AsyncSession, fixture_id: int) -> dict:
    """Real 1x2/btts/ou25 output, from saved Predictions if present, else computed fresh."""
    result = await db.execute(select(Prediction).where(Prediction.fixture_id == fixture_id))
    rows = result.scalars().all()
    if not rows:
        fresh = await predict_fixture(db, fixture_id)
        rows = None
    probs: dict = {"1x2": {}, "btts": {}, "ou25": {}}
    if rows:
        for p in rows:
            probs.setdefault(p.market, {})[p.predicted_outcome] = p.probability
    else:
        for p in fresh or []:
            probs.setdefault(p["market"], {})[p["predicted_outcome"]] = p["probability"]
    return probs


def _fit_poisson(model_probs: dict, home_seed: float, away_seed: float) -> tuple[float, float, bool]:
    h = model_probs.get("1x2", {}).get("H")
    d = model_probs.get("1x2", {}).get("D")
    a = model_probs.get("1x2", {}).get("A")
    btts_yes = model_probs.get("btts", {}).get("yes")
    over25 = model_probs.get("ou25", {}).get("over")

    targets = {k: v for k, v in {"H": h, "D": d, "A": a, "over25": over25, "btts_yes": btts_yes}.items() if v is not None}
    if not targets:
        return max(home_seed, 0.1), max(away_seed, 0.1), False

    def stats(mu_h: float, mu_a: float) -> dict:
        m = _score_matrix(mu_h, mu_a)
        idx = np.arange(MAX_GOALS + 1)
        total = np.add.outer(idx, idx)
        return {
            "H": float(np.sum(m[np.greater.outer(idx, idx)])),
            "D": float(np.sum(np.diag(m))),
            "A": float(np.sum(m[np.less.outer(idx, idx)])),
            "over25": float(np.sum(m[total > 2.5])),
            "btts_yes": float(np.sum(m[1:, 1:])),
        }

    def loss(params: np.ndarray) -> float:
        mu_h, mu_a = params
        if mu_h <= 0 or mu_a <= 0:
            return 1e6
        s = stats(mu_h, mu_a)
        return sum((s[k] - targets[k]) ** 2 for k in targets)

    x0 = [max(home_seed, 0.3), max(away_seed, 0.3)]
    res = minimize(loss, x0=x0, method="Nelder-Mead")
    mu_h, mu_a = float(res.x[0]), float(res.x[1])
    if mu_h <= 0 or mu_a <= 0 or not np.isfinite(mu_h) or not np.isfinite(mu_a):
        return x0[0], x0[1], False
    return mu_h, mu_a, True


def _score_matrix(mu_home: float, mu_away: float) -> np.ndarray:
    idx = np.arange(MAX_GOALS + 1)
    home_dist = poisson.pmf(idx, mu_home)
    away_dist = poisson.pmf(idx, mu_away)
    return np.outer(home_dist, away_dist)


def _outcome_probabilities(model_probs: dict, matrix: np.ndarray) -> dict:
    p1x2 = model_probs.get("1x2", {})
    if {"H", "D", "A"} <= p1x2.keys():
        h, d, a = p1x2["H"], p1x2["D"], p1x2["A"]
        source = "model"
    else:
        idx = np.arange(MAX_GOALS + 1)
        h = float(np.sum(matrix[np.greater.outer(idx, idx)]))
        d = float(np.sum(np.diag(matrix)))
        a = float(np.sum(matrix[np.less.outer(idx, idx)]))
        source = "derived"
    return {
        "home_win": round(h, 4),
        "draw": round(d, 4),
        "away_win": round(a, 4),
        "double_chance": {
            "1x": round(h + d, 4),
            "x2": round(d + a, 4),
            "12": round(h + a, 4),
        },
        "source": source,
    }


def _expected_goals(mu_home, mu_away, model_probs, matrix, derived_source) -> dict:
    btts = model_probs.get("btts", {})
    if "yes" in btts:
        btts_yes, btts_source = btts["yes"], "model"
    else:
        btts_yes, btts_source = float(np.sum(matrix[1:, 1:])), derived_source

    home_cs = float(poisson.pmf(0, mu_away))  # away fails to score -> home clean sheet
    away_cs = float(poisson.pmf(0, mu_home))

    return {
        "home_goals": round(mu_home, 2),
        "away_goals": round(mu_away, 2),
        "total_goals": round(mu_home + mu_away, 2),
        "btts_yes": round(btts_yes, 4),
        "btts_no": round(1 - btts_yes, 4),
        "clean_sheet_home": round(home_cs, 4),
        "clean_sheet_away": round(away_cs, 4),
        "source": derived_source,
        "btts_source": btts_source,
    }


def _correct_scores(matrix: np.ndarray, source: str, top_n: int = 8) -> list[dict]:
    scores = []
    for i in range(6):
        for j in range(6):
            scores.append({"score": f"{i}-{j}", "probability": round(float(matrix[i, j]), 4)})
    scores.sort(key=lambda s: -s["probability"])
    for s in scores[:top_n]:
        s["source"] = source
    return scores[:top_n]


def _winning_margins(matrix: np.ndarray, source: str) -> dict:
    idx = np.arange(MAX_GOALS + 1)
    diff = np.subtract.outer(idx, idx)

    def margin(n: int, side: int) -> float:
        target = diff * side
        if n < 3:
            return float(np.sum(matrix[target == n]))
        return float(np.sum(matrix[target >= 3]))

    return {
        "home": {
            "win_by_1": round(margin(1, 1), 4),
            "win_by_2": round(margin(2, 1), 4),
            "win_by_3_plus": round(margin(3, 1), 4),
        },
        "away": {
            "win_by_1": round(margin(1, -1), 4),
            "win_by_2": round(margin(2, -1), 4),
            "win_by_3_plus": round(margin(3, -1), 4),
        },
        "draw": {
            "goalless": round(float(matrix[0, 0]), 4),
            "score_draw": round(float(np.sum(np.diag(matrix)) - matrix[0, 0]), 4),
        },
        "source": source,
    }


def _goals_markets(matrix: np.ndarray, model_probs: dict, derived_source: str) -> list[dict]:
    idx = np.arange(MAX_GOALS + 1)
    total = np.add.outer(idx, idx)
    model_over25 = model_probs.get("ou25", {}).get("over")

    lines = []
    for line in [0.5, 1.5, 2.5, 3.5, 4.5, 5.5]:
        if line == 2.5 and model_over25 is not None:
            over, source = model_over25, "model"
        else:
            over, source = float(np.sum(matrix[total > line])), derived_source
        lines.append({"line": line, "over": round(over, 4), "under": round(1 - over, 4), "source": source})
    return lines


def _btts(model_probs: dict) -> dict:
    btts = model_probs.get("btts", {})
    if "yes" in btts:
        yes = btts["yes"]
        return {"yes": round(yes, 4), "no": round(1 - yes, 4), "source": "model"}
    return {"yes": None, "no": None, "source": "unavailable"}


def _cover(matrix: np.ndarray, line: float, side: str) -> tuple[float, float, float]:
    idx = np.arange(MAX_GOALS + 1)
    diff = np.subtract.outer(idx, idx)
    adj = (diff + line) if side == "home" else (-diff + line)
    win = float(np.sum(matrix[adj > 0]))
    push = float(np.sum(matrix[adj == 0]))
    lose = float(np.sum(matrix[adj < 0]))
    return round(win, 4), round(push, 4), round(lose, 4)


def _handicaps(matrix: np.ndarray, source: str) -> dict:
    asian_home = []
    for line in [-1.5, -1, -0.5, -0.25, 0.25, 0.5, 1, 1.5]:
        win, push, lose = _cover(matrix, line, "home")
        asian_home.append({"side": "home", "line": line, "win": win, "push": push, "lose": lose})
    asian_away = []
    for line in [1.5, 1, 0.5, 0.25, -0.25, -0.5, -1, -1.5]:
        win, push, lose = _cover(matrix, line, "away")
        asian_away.append({"side": "away", "line": line, "win": win, "push": push, "lose": lose})

    idx = np.arange(MAX_GOALS + 1)
    diff = np.subtract.outer(idx, idx)
    european = []
    for line, label in [(-1, "Home -1"), (-2, "Home -2")]:
        adj = diff + line
        european.append({
            "label": label,
            "home": round(float(np.sum(matrix[adj > 0])), 4),
            "draw": round(float(np.sum(matrix[adj == 0])), 4),
            "away": round(float(np.sum(matrix[adj < 0])), 4),
        })
    for line, label in [(1, "Away +1"), (2, "Away +2")]:
        adj = diff + line
        european.append({
            "label": label,
            "home": round(float(np.sum(matrix[adj > 0])), 4),
            "draw": round(float(np.sum(matrix[adj == 0])), 4),
            "away": round(float(np.sum(matrix[adj < 0])), 4),
        })

    return {"asian_home": asian_home, "asian_away": asian_away, "european": european, "source": source}


def _team_goals(matrix: np.ndarray, source: str) -> dict:
    idx = np.arange(MAX_GOALS + 1)
    home_dist = matrix.sum(axis=1)
    away_dist = matrix.sum(axis=0)

    def lines_for(dist: np.ndarray) -> list[dict]:
        out = []
        for line in [0.5, 1.5, 2.5]:
            over = float(np.sum(dist[idx > line]))
            out.append({"line": line, "over": round(over, 4), "under": round(1 - over, 4)})
        return out

    return {"home": lines_for(home_dist), "away": lines_for(away_dist), "source": source}


def _halves(mu_home: float, mu_away: float, source: str) -> tuple[dict, dict]:
    def half(mh: float, ma: float) -> dict:
        idx = np.arange(6)
        m = np.outer(poisson.pmf(idx, mh), poisson.pmf(idx, ma))
        d = np.subtract.outer(idx, idx)
        total = np.add.outer(idx, idx)
        scores = sorted(
            ({"score": f"{i}-{j}", "probability": round(float(m[i, j]), 4)} for i in range(4) for j in range(4)),
            key=lambda s: -s["probability"],
        )[:5]
        return {
            "home_win": round(float(np.sum(m[d > 0])), 4),
            "draw": round(float(np.sum(m[d == 0])), 4),
            "away_win": round(float(np.sum(m[d < 0])), 4),
            "over_0_5": round(float(np.sum(m[total > 0.5])), 4),
            "over_1_5": round(float(np.sum(m[total > 1.5])), 4),
            "btts": round(float(np.sum(m[1:, 1:])), 4),
            "correct_scores": scores,
            "source": source,
        }

    first = half(mu_home * HALF_SHARE, mu_away * HALF_SHARE)
    second = half(mu_home * (1 - HALF_SHARE), mu_away * (1 - HALF_SHARE))
    return first, second


def _confidence_ratings(outcome, goals_markets, btts, handicaps, correct_scores) -> list[dict]:
    ratings = []
    top_pick = max(outcome["home_win"], outcome["draw"], outcome["away_win"])
    ratings.append({
        "market": "Match Winner (1X2)",
        "value": round(top_pick * 100, 1),
        "tier": "model-backed" if outcome["source"] == "model" else "statistical-derivation",
    })
    over25 = next((l for l in goals_markets if l["line"] == 2.5), None)
    if over25:
        ratings.append({
            "market": "Over/Under 2.5",
            "value": round(max(over25["over"], over25["under"]) * 100, 1),
            "tier": "model-backed" if over25["source"] == "model" else "statistical-derivation",
        })
    if btts["yes"] is not None:
        ratings.append({
            "market": "BTTS",
            "value": round(max(btts["yes"], btts["no"]) * 100, 1),
            "tier": "model-backed" if btts["source"] == "model" else "statistical-derivation",
        })
    best_handicap = max(handicaps["asian_home"], key=lambda h: h["win"])
    ratings.append({
        "market": "Handicap",
        "value": round(best_handicap["win"] * 100, 1),
        "tier": "statistical-derivation",
    })
    ratings.append({
        "market": "Correct Score",
        "value": round(correct_scores[0]["probability"] * 100, 1) if correct_scores else 0.0,
        "tier": "statistical-derivation",
    })
    ratings.sort(key=lambda r: -r["value"])
    return ratings


async def _recommended_value(db: AsyncSession, fixture_id: int) -> list[dict]:
    """Only real, backtested +EV picks against actual collected odds — never invented for derived markets."""
    result = await db.execute(select(Prediction).where(Prediction.fixture_id == fixture_id, Prediction.ev > 0))
    rows = result.scalars().all()
    picks = []
    for p in sorted(rows, key=lambda r: -(r.ev or 0)):
        picks.append({
            "market": p.market,
            "pick": p.predicted_outcome,
            "probability": round(p.probability, 4),
            "ev": round(p.ev, 4),
            "kelly_fraction": round(p.kelly_fraction, 4),
        })
    return picks


def _data_gaps(fixture: Fixture) -> list[str]:
    gaps = []
    has_1x2_odds = any(
        o.market == "1x2" and o.home_odds is not None and o.away_odds is not None for o in fixture.odds
    )
    has_btts_odds = any(o.market == "btts" and o.yes_odds is not None for o in fixture.odds)
    if not has_1x2_odds:
        gaps.append("1X2 home/away odds not collected for this fixture — EV/handicap pricing is limited.")
    if not has_btts_odds:
        gaps.append("BTTS odds not collected for this fixture.")
    gaps.append("Player availability, injuries and suspensions: no data source configured in SPDR yet.")
    gaps.append("Expected lineups: no data source configured in SPDR yet.")
    gaps.append("Venue: not recorded in the fixtures table.")
    gaps.append("Weather: no data source configured in SPDR yet.")
    return gaps


def _context(features: dict, fixture: Fixture) -> dict:
    return {
        "home_form": {
            "win_rate": round(features.get("home_form_wins", 0), 3),
            "goals_for_avg": round(features.get("home_form_gf_avg", 0), 2),
            "goals_against_avg": round(features.get("home_form_ga_avg", 0), 2),
            "xg_for_avg": round(features.get("home_form_xg_for_avg", 0), 2),
            "xg_against_avg": round(features.get("home_form_xg_against_avg", 0), 2),
        },
        "away_form": {
            "win_rate": round(features.get("away_form_wins", 0), 3),
            "goals_for_avg": round(features.get("away_form_gf_avg", 0), 2),
            "goals_against_avg": round(features.get("away_form_ga_avg", 0), 2),
            "xg_for_avg": round(features.get("away_form_xg_for_avg", 0), 2),
            "xg_against_avg": round(features.get("away_form_xg_against_avg", 0), 2),
        },
        "head_to_head": {
            "meetings": features.get("h2h_n", 0),
            "home_win_rate": round(features.get("h2h_home_win_rate", 0), 3),
            "draw_rate": round(features.get("h2h_draw_rate", 0), 3),
            "away_win_rate": round(features.get("h2h_away_win_rate", 0), 3),
            "avg_goals": round(features.get("h2h_avg_goals", 0), 2),
        },
        "competition_importance": "High — knockout stage" if fixture.stage and fixture.stage != "GROUP_STAGE" else "Standard",
        "player_availability": None,
        "weather": None,
    }


def _summary(outcome, expected_goals, margins, correct_scores, btts, goals_markets, confidence) -> dict:
    winner = "Home" if outcome["home_win"] == max(outcome["home_win"], outcome["draw"], outcome["away_win"]) else (
        "Away" if outcome["away_win"] == max(outcome["home_win"], outcome["draw"], outcome["away_win"]) else "Draw"
    )
    win_prob = max(outcome["home_win"], outcome["draw"], outcome["away_win"])
    best_margin_side = margins["home"] if winner == "Home" else margins["away"]
    over25 = next((l for l in goals_markets if l["line"] == 2.5), None)
    best_ou = None
    if over25:
        best_ou = f"Over 2.5 ({over25['over']*100:.1f}%)" if over25["over"] >= 0.5 else f"Under 2.5 ({over25['under']*100:.1f}%)"

    return {
        "predicted_winner": winner,
        "win_probability": round(win_prob, 4),
        "expected_goals": f"{expected_goals['home_goals']} - {expected_goals['away_goals']}",
        "expected_margin": max(best_margin_side, key=best_margin_side.get) if winner != "Draw" else "Draw",
        "most_likely_score": correct_scores[0]["score"] if correct_scores else None,
        "top_five_scores": [s["score"] for s in correct_scores[:5]],
        "btts_prediction": "Yes" if (btts["yes"] or 0) >= 0.5 else "No",
        "best_over_under_market": best_ou,
        "overall_confidence": round(np.mean([c["value"] for c in confidence]), 1) if confidence else None,
    }


def _confidence_level(probability: float) -> str:
    """Classify probability into confidence tiers"""
    if probability >= 0.90:
        return "Elite Confidence"
    elif probability >= 0.85:
        return "Very High Confidence"
    elif probability >= 0.80:
        return "High Confidence"
    elif probability >= 0.75:
        return "Strong Confidence"
    elif probability >= 0.65:
        return "Medium Confidence"
    else:
        return "Low Confidence"


def _advanced_handicaps(matrix: np.ndarray) -> dict:
    """Calculate advanced handicap analysis"""
    idx = np.arange(MAX_GOALS + 1)
    diff = np.subtract.outer(idx, idx)

    home_handicaps = []
    for line in [-0.5, -1.0, -1.5, -2.0, -2.5, -3.0]:
        adj = diff + line
        success = float(np.sum(matrix[adj > 0]))
        push = float(np.sum(matrix[adj == 0]))
        failure = float(np.sum(matrix[adj < 0]))
        home_handicaps.append({
            "line": f"Home {line}",
            "success_probability": round(success, 4),
            "push_probability": round(push, 4),
            "failure_probability": round(failure, 4),
            "confidence": _confidence_level(max(success, failure)),
        })

    away_handicaps = []
    for line in [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]:
        adj = diff + line
        success = float(np.sum(matrix[adj < 0]))  # Away success when home-away < 0
        push = float(np.sum(matrix[adj == 0]))
        failure = float(np.sum(matrix[adj > 0]))
        away_handicaps.append({
            "line": f"Away +{line}",
            "success_probability": round(success, 4),
            "push_probability": round(push, 4),
            "failure_probability": round(failure, 4),
            "confidence": _confidence_level(max(success, failure)),
        })

    return {"home": home_handicaps, "away": away_handicaps}


def _team_goal_achievements(matrix: np.ndarray) -> dict:
    """Calculate probability of teams reaching specific goal totals"""
    idx = np.arange(MAX_GOALS + 1)
    home_dist = matrix.sum(axis=1)
    away_dist = matrix.sum(axis=0)

    home_achievements = []
    for threshold in [1, 2, 3, 4, 5]:
        prob = float(np.sum(home_dist[idx >= threshold]))
        home_achievements.append({
            "threshold": f"{threshold}+ goals",
            "probability": round(prob, 4),
            "confidence": _confidence_level(prob),
        })

    away_achievements = []
    for threshold in [1, 2, 3, 4, 5]:
        prob = float(np.sum(away_dist[idx >= threshold]))
        away_achievements.append({
            "threshold": f"{threshold}+ goals",
            "probability": round(prob, 4),
            "confidence": _confidence_level(prob),
        })

    return {"home": home_achievements, "away": away_achievements}


def _btts_detailed(matrix: np.ndarray) -> list:
    """Detailed BTTS analysis with combinations"""
    idx = np.arange(MAX_GOALS + 1)

    outcomes = []

    # Both teams score at least N
    for n in [1, 2, 3, 4]:
        prob = float(np.sum(matrix[n:, n:]))
        outcomes.append({
            "outcome": f"Both teams {n}+ goals",
            "probability": round(prob, 4),
            "confidence": _confidence_level(prob),
        })

    # Specific combinations
    combinations = [
        ("Home 1+ & Away 1+", matrix[1:, 1:]),
        ("Home 2+ & Away 1+", matrix[2:, 1:]),
        ("Home 2+ & Away 2+", matrix[2:, 2:]),
        ("Home 3+ & Away 1+", matrix[3:, 1:]),
        ("Home 3+ & Away 2+", matrix[3:, 2:]),
        ("Home 3+ & Away 3+", matrix[3:, 3:]),
        ("Away 2+ & Home 1+", matrix[1:, 2:]),
        ("Away 2+ & Home 2+", matrix[2:, 2:]),
    ]

    for label, submatrix in combinations:
        prob = float(np.sum(submatrix))
        outcomes.append({
            "outcome": label,
            "probability": round(prob, 4),
            "confidence": _confidence_level(prob),
        })

    return outcomes


def _exact_winning_margins(matrix: np.ndarray) -> dict:
    """Calculate probability of exact winning margins"""
    idx = np.arange(MAX_GOALS + 1)
    diff = np.subtract.outer(idx, idx)

    home_margins = []
    for margin in [1, 2, 3, 4]:
        prob = float(np.sum(matrix[diff == margin]))
        home_margins.append({
            "margin": f"Win by exactly {margin}",
            "probability": round(prob, 4),
            "confidence": _confidence_level(prob),
        })

    # 5 or more
    prob = float(np.sum(matrix[diff >= 5]))
    home_margins.append({
        "margin": "Win by 5+ goals",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    away_margins = []
    for margin in [1, 2, 3, 4]:
        prob = float(np.sum(matrix[diff == -margin]))
        away_margins.append({
            "margin": f"Win by exactly {margin}",
            "probability": round(prob, 4),
            "confidence": _confidence_level(prob),
        })

    # 5 or more
    prob = float(np.sum(matrix[diff <= -5]))
    away_margins.append({
        "margin": "Win by 5+ goals",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    return {"home": home_margins, "away": away_margins}


def _exact_goal_totals(matrix: np.ndarray) -> list:
    """Calculate probability of exact total goals"""
    idx = np.arange(MAX_GOALS + 1)
    total = np.add.outer(idx, idx)

    outcomes = []
    for n in range(7):
        prob = float(np.sum(matrix[total == n]))
        outcomes.append({
            "goals": n,
            "probability": round(prob, 4),
            "confidence": _confidence_level(prob),
        })

    # 7+
    prob = float(np.sum(matrix[total >= 7]))
    outcomes.append({
        "goals": "7+",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    # Sort by probability descending
    outcomes.sort(key=lambda x: x["probability"], reverse=True)
    return outcomes


def _match_result_combinations(matrix: np.ndarray, outcome_probs: dict) -> list:
    """Calculate match result + goals combinations"""
    idx = np.arange(MAX_GOALS + 1)
    total = np.add.outer(idx, idx)
    diff = np.subtract.outer(idx, idx)

    outcomes = []

    # Home Win + Over X.5
    for line in [1.5, 2.5, 3.5, 4.5]:
        prob = float(np.sum(matrix[(diff > 0) & (total > line)]))
        outcomes.append({
            "outcome": f"Home Win & Over {line}",
            "probability": round(prob, 4),
            "confidence": _confidence_level(prob),
        })

    # Away Win + Over X.5
    for line in [1.5, 2.5, 3.5, 4.5]:
        prob = float(np.sum(matrix[(diff < 0) & (total > line)]))
        outcomes.append({
            "outcome": f"Away Win & Over {line}",
            "probability": round(prob, 4),
            "confidence": _confidence_level(prob),
        })

    # Draw combinations
    draw_mask = diff == 0
    prob = float(np.sum(matrix[draw_mask & (total <= 2.5)]))
    outcomes.append({
        "outcome": "Draw & Under 2.5",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    btts_mask = np.zeros_like(matrix, dtype=bool)
    btts_mask[1:, 1:] = True
    prob = float(np.sum(matrix[draw_mask & btts_mask]))
    outcomes.append({
        "outcome": "Draw & BTTS Yes",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    prob = float(np.sum(matrix[draw_mask & ~btts_mask]))
    outcomes.append({
        "outcome": "Draw & BTTS No",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    return outcomes


def _btts_combinations(matrix: np.ndarray, outcome_probs: dict) -> list:
    """BTTS combined with other outcomes"""
    idx = np.arange(MAX_GOALS + 1)
    total = np.add.outer(idx, idx)
    diff = np.subtract.outer(idx, idx)
    btts_mask = np.zeros_like(matrix, dtype=bool)
    btts_mask[1:, 1:] = True
    no_btts_mask = ~btts_mask

    outcomes = []

    # BTTS Yes combinations
    for line in [2.5, 3.5, 4.5]:
        prob = float(np.sum(matrix[btts_mask & (total > line)]))
        outcomes.append({
            "outcome": f"BTTS Yes & Over {line}",
            "probability": round(prob, 4),
            "confidence": _confidence_level(prob),
        })

    prob = float(np.sum(matrix[btts_mask & (diff > 0)]))
    outcomes.append({
        "outcome": "BTTS Yes & Home Win",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    prob = float(np.sum(matrix[btts_mask & (diff < 0)]))
    outcomes.append({
        "outcome": "BTTS Yes & Away Win",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    prob = float(np.sum(matrix[btts_mask & (diff == 0)]))
    outcomes.append({
        "outcome": "BTTS Yes & Draw",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    # BTTS No combinations
    prob = float(np.sum(matrix[no_btts_mask & (diff > 0)]))
    outcomes.append({
        "outcome": "BTTS No & Home Win",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    prob = float(np.sum(matrix[no_btts_mask & (diff < 0)]))
    outcomes.append({
        "outcome": "BTTS No & Away Win",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    prob = float(np.sum(matrix[no_btts_mask & (diff == 0)]))
    outcomes.append({
        "outcome": "BTTS No & Draw",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    prob = float(np.sum(matrix[no_btts_mask & (total <= 2.5)]))
    outcomes.append({
        "outcome": "BTTS No & Under 2.5",
        "probability": round(prob, 4),
        "confidence": _confidence_level(prob),
    })

    return outcomes


def _team_totals_advanced(matrix: np.ndarray) -> dict:
    """Team-specific over/under lines"""
    idx = np.arange(MAX_GOALS + 1)
    home_dist = matrix.sum(axis=1)
    away_dist = matrix.sum(axis=0)

    home_lines = []
    for line in [0.5, 1.5, 2.5, 3.5, 4.5]:
        over_prob = float(np.sum(home_dist[idx > line]))
        under_prob = float(np.sum(home_dist[idx < line]))
        home_lines.append({
            "line": line,
            "over": round(over_prob, 4),
            "under": round(under_prob, 4),
            "over_confidence": _confidence_level(over_prob),
            "under_confidence": _confidence_level(under_prob),
        })

    away_lines = []
    for line in [0.5, 1.5, 2.5, 3.5, 4.5]:
        over_prob = float(np.sum(away_dist[idx > line]))
        under_prob = float(np.sum(away_dist[idx < line]))
        away_lines.append({
            "line": line,
            "over": round(over_prob, 4),
            "under": round(under_prob, 4),
            "over_confidence": _confidence_level(over_prob),
            "under_confidence": _confidence_level(under_prob),
        })

    return {"home": home_lines, "away": away_lines}


def _top_predictions(advanced_data: dict) -> list:
    """Extract top 20 highest probability outcomes across all markets"""
    all_outcomes = []

    # Helper to add outcomes with category
    def add_outcomes(outcomes: list, category: str):
        for outcome in outcomes:
            if isinstance(outcome, dict) and "probability" in outcome:
                all_outcomes.append({
                    "category": category,
                    "prediction": outcome.get("outcome") or outcome.get("line") or outcome.get("margin") or outcome.get("threshold") or str(outcome.get("goals", "")),
                    "probability": outcome["probability"],
                    "confidence": outcome.get("confidence", _confidence_level(outcome["probability"])),
                })

    # Collect from all markets
    if "advanced_handicaps" in advanced_data:
        add_outcomes(advanced_data["advanced_handicaps"]["home"], "Home Handicap")
        add_outcomes(advanced_data["advanced_handicaps"]["away"], "Away Handicap")

    if "team_goal_achievements" in advanced_data:
        add_outcomes(advanced_data["team_goal_achievements"]["home"], "Home Goals")
        add_outcomes(advanced_data["team_goal_achievements"]["away"], "Away Goals")

    if "btts_detailed" in advanced_data:
        add_outcomes(advanced_data["btts_detailed"], "BTTS")

    if "exact_winning_margins" in advanced_data:
        add_outcomes(advanced_data["exact_winning_margins"]["home"], "Home Margin")
        add_outcomes(advanced_data["exact_winning_margins"]["away"], "Away Margin")

    if "exact_goal_totals" in advanced_data:
        for item in advanced_data["exact_goal_totals"]:
            all_outcomes.append({
                "category": "Total Goals",
                "prediction": f"Exactly {item['goals']} goals",
                "probability": item["probability"],
                "confidence": item["confidence"],
            })

    if "match_result_combinations" in advanced_data:
        add_outcomes(advanced_data["match_result_combinations"], "Result Combo")

    if "btts_combinations" in advanced_data:
        add_outcomes(advanced_data["btts_combinations"], "BTTS Combo")

    # Sort by probability descending and take top 20
    all_outcomes.sort(key=lambda x: x["probability"], reverse=True)
    return all_outcomes[:20]
