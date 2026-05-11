"""
utils/prediction.py
Model loading and prediction helpers.
"""

import numpy as np
import joblib
import os
from datetime import date, timedelta

BASE_DIR      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH    = os.path.join(BASE_DIR, "model.pkl")
ENCODER_PATH  = os.path.join(BASE_DIR, "encoders.pkl")
SCALER_PATH   = os.path.join(BASE_DIR, "scaler.pkl")
FEATURES_PATH = os.path.join(BASE_DIR, "feature_cols.pkl")

_model        = None
_encoders     = None
_scaler       = None
_feature_cols = None


def _load_artifacts():
    """Lazy-load model artifacts once."""
    global _model, _encoders, _scaler, _feature_cols
    if _model is None:
        _model        = joblib.load(MODEL_PATH)
        _encoders     = joblib.load(ENCODER_PATH)
        _scaler       = joblib.load(SCALER_PATH)
        _feature_cols = joblib.load(FEATURES_PATH)


def load_model():
    _load_artifacts()
    return _model


def predict_demand(input_dict: dict) -> dict:
    """
    Predict demand for a single input dict.
    Returns {'prediction': int, 'confidence_low': int, 'confidence_high': int}
    """
    from utils.preprocessing import preprocess_input
    _load_artifacts()

    X = preprocess_input(input_dict, _encoders, _scaler, _feature_cols)
    pred = float(_model.predict(X)[0])
    pred = max(1, round(pred))

    # Confidence band ±12 %
    low  = max(1, int(pred * 0.88))
    high = int(pred * 1.12)

    return {
        "prediction":      pred,
        "confidence_low":  low,
        "confidence_high": high,
    }


def forecast_series(input_dict: dict, days: int = 30) -> list:
    """
    Generate a multi-day demand forecast.
    Returns list of {'date': str, 'demand': int} dicts.
    """
    from utils.preprocessing import preprocess_input
    _load_artifacts()

    results    = []
    start_date = date.today()

    # Rolling estimates for lag features
    lag_1   = float(input_dict.get("units_sold_lag_1", input_dict.get("current_inventory", 60)))
    lag_7   = float(input_dict.get("units_sold_lag_7", lag_1))
    lag_14  = float(input_dict.get("units_sold_lag_14", lag_1))
    roll_7  = float(input_dict.get("rolling_mean_7", lag_1))
    roll_30 = float(input_dict.get("rolling_mean_30", lag_1))

    recent_7  = [lag_1] * 7
    recent_30 = [lag_1] * 30

    for i in range(days):
        current_date = start_date + timedelta(days=i)
        inp = dict(input_dict)
        inp["Date"]                = str(current_date)
        inp["units_sold_lag_1"]    = lag_1
        inp["units_sold_lag_7"]    = lag_7
        inp["units_sold_lag_14"]   = lag_14
        inp["rolling_mean_7"]      = roll_7
        inp["rolling_mean_30"]     = roll_30

        X    = preprocess_input(inp, _encoders, _scaler, _feature_cols)
        pred = max(1, round(float(_model.predict(X)[0])))

        results.append({"date": str(current_date), "demand": pred})

        # Update rolling state
        recent_7  = recent_7[1:]  + [pred]
        recent_30 = recent_30[1:] + [pred]
        lag_1   = pred
        lag_7   = recent_7[0]  if len(recent_7)  >= 7  else pred
        lag_14  = recent_30[0] if len(recent_30) >= 14 else pred
        roll_7  = np.mean(recent_7)
        roll_30 = np.mean(recent_30)

    return results
