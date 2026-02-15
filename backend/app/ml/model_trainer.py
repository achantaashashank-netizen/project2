"""
Trains and persists the Random Forest model for playoff series prediction.
"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score
from sklearn.preprocessing import StandardScaler

from app.ml.feature_engineering import FEATURE_COLS

DATA_DIR = Path(__file__).parent / "data"
MODEL_PATH = DATA_DIR / "playoff_model.joblib"
SCALER_PATH = DATA_DIR / "feature_scaler.joblib"


def train_model(df: pd.DataFrame) -> tuple:
    """
    Trains RandomForest on historical series data.
    Returns (model, scaler, cv_accuracy).
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Use only rows that have all required columns; fill missing with 0
    training_cols = [c for c in FEATURE_COLS if c in df.columns]
    # recent_form columns may not be in historical data — fill with 0.5
    X_df = pd.DataFrame(index=df.index)
    for col in FEATURE_COLS:
        if col in df.columns:
            X_df[col] = df[col].fillna(0)
        elif col in ("recent_form_higher", "recent_form_lower"):
            X_df[col] = 0.5
        else:
            X_df[col] = 0.0

    X = X_df.values.astype(np.float64)
    y = df["higher_seed_won"].values.astype(int)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=6,
        min_samples_leaf=3,
        random_state=42,
        class_weight="balanced",
    )
    model.fit(X_scaled, y)

    cv_scores = cross_val_score(model, X_scaled, y, cv=min(5, len(y) // 5), scoring="accuracy")
    cv_accuracy = float(cv_scores.mean())
    print(f"[ML] Model trained on {len(y)} series. CV accuracy: {cv_accuracy:.3f} ± {cv_scores.std():.3f}")

    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    print(f"[ML] Model saved to {MODEL_PATH}")

    return model, scaler, cv_accuracy


def load_or_train_model() -> tuple:
    """
    Loads existing model+scaler from disk, or trains new ones if not found.
    Returns (model, scaler).
    """
    if MODEL_PATH.exists() and SCALER_PATH.exists():
        print("[ML] Loading existing model from disk...")
        model = joblib.load(MODEL_PATH)
        scaler = joblib.load(SCALER_PATH)
        return model, scaler

    print("[ML] No saved model found. Training new model...")
    from app.ml.historical_data import fetch_or_load_historical_data
    df = fetch_or_load_historical_data()

    if df.empty or len(df) < 10:
        raise RuntimeError(
            "Insufficient historical data to train model. "
            "Check nba_api connectivity and try again."
        )

    model, scaler, _ = train_model(df)
    return model, scaler
