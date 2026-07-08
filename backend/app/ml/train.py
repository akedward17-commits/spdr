"""
Train XGBoost models for 1x2, BTTS, and O/U 2.5.
Run this script after collecting enough historical data (recommend 1+ season).
Output: three calibrated models saved to ml/models/
"""
import asyncio
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import train_test_split
from sklearn.metrics import brier_score_loss
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier
from app.features.engineer import FEATURE_COLS

MODELS_DIR = Path(__file__).resolve().parents[3] / "ml" / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def train_all(df: pd.DataFrame):
    """Train and save all three models from a dataset DataFrame."""
    df = df.dropna(subset=FEATURE_COLS)
    X = df[FEATURE_COLS].values

    results = {}
    results["1x2"] = _train_multiclass(X, df["label_1x2"].values, "1x2")
    results["btts"] = _train_binary(X, df["label_btts"].values, "btts")
    results["ou25"] = _train_binary(X, df["label_ou25"].values, "ou25")
    return results


def _train_multiclass(X, y_str, name: str) -> dict:
    # XGBoost 3.x requires integer labels — encode A/D/H -> 0/1/2
    le = LabelEncoder()
    y = le.fit_transform(y_str)   # sorted: A=0, D=1, H=2

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    base = XGBClassifier(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="mlogloss",
        random_state=42,
    )
    model = CalibratedClassifierCV(base, method="isotonic", cv=5)
    model.fit(X_train, y_train)

    proba = model.predict_proba(X_test)
    brier = np.mean([
        brier_score_loss((y_test == i).astype(int), proba[:, i])
        for i in range(len(le.classes_))
    ])

    path = MODELS_DIR / f"model_{name}.joblib"
    joblib.dump({
        "model": model,
        "feature_cols": FEATURE_COLS,
        "label_encoder": le,
        "classes": list(le.classes_),   # ['A', 'D', 'H']
    }, path)
    print(f"[{name}] Brier: {brier:.4f} | classes: {list(le.classes_)} | train: {len(X_train)} | saved")
    return {"brier": brier, "n_train": len(X_train), "n_test": len(X_test)}


def _train_binary(X, y, name: str) -> dict:
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    base = XGBClassifier(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss",
        random_state=42,
    )
    model = CalibratedClassifierCV(base, method="isotonic", cv=5)
    model.fit(X_train, y_train)

    proba = model.predict_proba(X_test)[:, 1]
    brier = brier_score_loss(y_test, proba)

    path = MODELS_DIR / f"model_{name}.joblib"
    joblib.dump({
        "model": model,
        "feature_cols": FEATURE_COLS,
        "label_encoder": None,
        "classes": [0, 1],
    }, path)
    print(f"[{name}] Brier: {brier:.4f} | train: {len(X_train)} | saved")
    return {"brier": brier, "n_train": len(X_train), "n_test": len(X_test)}


async def run_training():
    from app.db.database import AsyncSessionLocal
    from app.features.engineer import build_dataset

    async with AsyncSessionLocal() as db:
        print("Building dataset from DB...")
        df = await build_dataset(db)
        print(f"Dataset: {len(df)} rows")
        if len(df) < 100:
            print("Not enough data yet.")
            return
        train_all(df)
        print("Training complete. Models saved to ml/models/")


if __name__ == "__main__":
    asyncio.run(run_training())
