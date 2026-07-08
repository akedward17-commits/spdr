"""
Load trained models and generate predictions + EV for a fixture.
Then call Fable 5 for a plain-language explanation.
"""
import joblib
import numpy as np
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from app.features.engineer import build_fixture_features, FEATURE_COLS
from app.db.models import Fixture, Prediction, Odds
from app.core.config import settings
from sqlalchemy import select
from sqlalchemy.orm import selectinload

MODELS_DIR = Path(__file__).resolve().parents[3] / "ml" / "models"
MODEL_VERSION = "v1"


def _load_model(market: str):
    path = MODELS_DIR / f"model_{market}.joblib"
    if not path.exists():
        return None
    return joblib.load(path)


def _market_implied_prob(odds: float) -> float:
    """Convert decimal odds to implied probability, removing the overround."""
    return 1.0 / odds if odds and odds > 1 else None


def _ev(model_prob: float, decimal_odds: float) -> float:
    return round(model_prob * decimal_odds - 1, 4)


def _kelly(model_prob: float, decimal_odds: float, fraction: float = 0.25) -> float:
    b = decimal_odds - 1
    q = 1 - model_prob
    k = (b * model_prob - q) / b
    return round(max(0.0, k) * fraction, 4)


async def predict_fixture(db: AsyncSession, fixture_id: int) -> list[dict]:
    """Generate predictions for all three markets for a fixture. Returns list of prediction dicts."""
    features = await build_fixture_features(db, fixture_id)
    if not features:
        return []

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
        return []

    X = np.array([[features.get(c, 0.0) for c in FEATURE_COLS]])
    predictions = []

    # 1x2  — emit all three outcomes; EV/Kelly only when odds exist
    m1x2 = _load_model("1x2")
    if m1x2:
        raw_proba = m1x2["model"].predict_proba(X)[0]
        proba = dict(zip(m1x2["classes"], raw_proba))
        best_odds_1x2 = _get_best_odds(fixture.odds, "1x2")
        for outcome, label in [("H", "home"), ("D", "draw"), ("A", "away")]:
            prob = float(proba.get(outcome, 0.0))
            odds_val = best_odds_1x2.get(label)
            predictions.append({
                "market": "1x2",
                "predicted_outcome": outcome,
                "probability": round(prob, 4),
                "market_implied_prob": _market_implied_prob(odds_val) if odds_val else None,
                "ev": _ev(prob, odds_val) if odds_val else 0.0,
                "kelly_fraction": _kelly(prob, odds_val, settings.QUARTER_KELLY) if odds_val else 0.0,
                "odds": odds_val,
            })

    # BTTS
    mbtts = _load_model("btts")
    if mbtts:
        prob_yes = float(mbtts["model"].predict_proba(X)[0][1])
        best_odds_btts = _get_best_odds(fixture.odds, "btts")
        for outcome, prob, key in [("yes", prob_yes, "yes"), ("no", 1 - prob_yes, "no")]:
            odds_val = best_odds_btts.get(key)
            predictions.append({
                "market": "btts",
                "predicted_outcome": outcome,
                "probability": round(prob, 4),
                "market_implied_prob": _market_implied_prob(odds_val) if odds_val else None,
                "ev": _ev(prob, odds_val) if odds_val else 0.0,
                "kelly_fraction": _kelly(prob, odds_val, settings.QUARTER_KELLY) if odds_val else 0.0,
                "odds": odds_val,
            })

    # O/U 2.5
    mou = _load_model("ou25")
    if mou:
        prob_over = float(mou["model"].predict_proba(X)[0][1])
        best_odds_ou = _get_best_odds(fixture.odds, "ou25")
        for outcome, prob, key in [("over", prob_over, "over"), ("under", 1 - prob_over, "under")]:
            odds_val = best_odds_ou.get(key)
            predictions.append({
                "market": "ou25",
                "predicted_outcome": outcome,
                "probability": round(prob, 4),
                "market_implied_prob": _market_implied_prob(odds_val) if odds_val else None,
                "ev": _ev(prob, odds_val) if odds_val else 0.0,
                "kelly_fraction": _kelly(prob, odds_val, settings.QUARTER_KELLY) if odds_val else 0.0,
                "odds": odds_val,
            })

    # Get Fable 5 explanation for best EV pick
    top_pred = max(predictions, key=lambda p: p["ev"]) if predictions else None
    if top_pred:
        explanation = await _get_explanation(fixture, features, predictions)
        top_pred["explanation"] = explanation

    return predictions


def _get_best_odds(odds_list, market: str) -> dict:
    best = {}
    for o in odds_list:
        if o.market != market:
            continue
        if market == "1x2":
            if not best or (o.home_odds and o.home_odds > best.get("home", 0)):
                best = {"home": o.home_odds, "draw": o.draw_odds, "away": o.away_odds}
        elif market == "btts":
            if not best or (o.yes_odds and o.yes_odds > best.get("yes", 0)):
                best = {"yes": o.yes_odds, "no": o.no_odds}
        elif market == "ou25":
            if not best or (o.over_odds and o.over_odds > best.get("over", 0)):
                best = {"over": o.over_odds, "under": o.under_odds}
    return best


async def _get_explanation(fixture: Fixture, features: dict, predictions: list[dict]) -> str:
    if not settings.ANTHROPIC_API_KEY:
        return ""

    import anthropic
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    home = fixture.home_team.name if fixture.home_team else "Home"
    away = fixture.away_team.name if fixture.away_team else "Away"

    pred_summary = "\n".join(
        f"- {p['market']} {p['predicted_outcome']}: {p['probability']:.1%} prob, EV {p['ev']:+.3f}"
        for p in sorted(predictions, key=lambda p: p["ev"], reverse=True)[:4]
    )

    prompt = f"""You are a soccer analyst. Briefly explain the model's top predictions for this match.

Match: {home} vs {away} ({fixture.league.name if fixture.league else 'Unknown'})

Key stats:
- {home} form: {features.get('home_form_wins', 0):.0%} wins, {features.get('home_form_gf_avg', 0):.1f} goals/game scored, {features.get('home_form_ga_avg', 0):.1f} conceded
- {away} form: {features.get('away_form_wins', 0):.0%} wins, {features.get('away_form_gf_avg', 0):.1f} goals/game scored, {features.get('away_form_ga_avg', 0):.1f} conceded
- H2H: {features.get('h2h_home_win_rate', 0):.0%} home wins in last {features.get('h2h_n', 0)} meetings

Top model predictions:
{pred_summary}

Write 3-4 sentences explaining the key factors behind these predictions. Be direct and analytical."""

    try:
        message = await client.messages.create(
            model="claude-fable-5",
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text
    except Exception:
        return ""


async def save_predictions(db: AsyncSession, fixture_id: int, predictions: list[dict]):
    from sqlalchemy import delete
    await db.execute(delete(Prediction).where(Prediction.fixture_id == fixture_id))

    for p in predictions:
        pred = Prediction(
            fixture_id=fixture_id,
            model_version=MODEL_VERSION,
            market=p["market"],
            predicted_outcome=p["predicted_outcome"],
            probability=p["probability"],
            market_implied_prob=p.get("market_implied_prob"),
            ev=p["ev"],
            kelly_fraction=p["kelly_fraction"],
            explanation=p.get("explanation", ""),
        )
        db.add(pred)

    await db.commit()
