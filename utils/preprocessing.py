"""
utils/preprocessing.py
Data loading, cleaning, and feature engineering for the inventory forecasting system.
Adapted for: dataset/retail_store_inventory.csv
Columns: Date, Store ID, Product ID, Category, Region, Inventory Level,
         Units Sold, Units Ordered, Demand Forecast, Price, Discount,
         Weather Condition, Holiday/Promotion, Competitor Pricing, Seasonality
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder, StandardScaler
import joblib
import os

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET_PATH = os.path.join(BASE_DIR, "dataset", "retail_store_inventory.csv")
SCALER_PATH  = os.path.join(BASE_DIR, "scaler.pkl")
ENCODER_PATH = os.path.join(BASE_DIR, "encoders.pkl")

# Categorical columns to encode (using cleaned names)
CAT_COLS = ["Store_ID", "Product_ID", "Category", "Region",
            "Weather_Condition", "Seasonality"]

# Numerical columns to scale
NUM_COLS = ["Price", "Discount", "Competitor_Pricing",
            "Inventory_Level", "Units_Ordered"]

FEATURE_COLS = [
    "Store_ID", "Product_ID", "Category", "Region",
    "Inventory_Level", "Units_Ordered", "Price", "Discount",
    "Weather_Condition", "Holiday_Promotion", "Competitor_Pricing",
    "Seasonality", "day", "month", "year", "weekday",
    "is_weekend", "quarter", "is_holiday_season",
    "units_sold_lag_1", "units_sold_lag_7", "units_sold_lag_14",
    "rolling_mean_7", "rolling_mean_30",
]

TARGET_COL = "Units_Sold"


# ── Data Loading ───────────────────────────────────────────────────────────
def load_raw_data(path: str = DATASET_PATH) -> pd.DataFrame:
    """Load CSV, rename columns to safe names, and do basic cleaning."""
    df = pd.read_csv(path, parse_dates=["Date"])

    # Rename columns with spaces/slashes to safe underscored names
    df.rename(columns={
        "Store ID":           "Store_ID",
        "Product ID":         "Product_ID",
        "Inventory Level":    "Inventory_Level",
        "Units Sold":         "Units_Sold",
        "Units Ordered":      "Units_Ordered",
        "Demand Forecast":    "Demand_Forecast",
        "Weather Condition":  "Weather_Condition",
        "Holiday/Promotion":  "Holiday_Promotion",
        "Competitor Pricing": "Competitor_Pricing",
    }, inplace=True)

    df.dropna(inplace=True)
    df = df[df["Units_Sold"] > 0]
    df.sort_values(["Store_ID", "Product_ID", "Date"], inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df


# ── Feature Engineering ────────────────────────────────────────────────────
def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add time, lag, and rolling features."""
    df = df.copy()

    # Time-based features
    df["day"]               = df["Date"].dt.day
    df["month"]             = df["Date"].dt.month
    df["year"]              = df["Date"].dt.year
    df["weekday"]           = df["Date"].dt.weekday
    df["is_weekend"]        = (df["weekday"] >= 5).astype(int)
    df["quarter"]           = df["Date"].dt.quarter
    df["is_holiday_season"] = ((df["month"] == 12) | (df["month"] == 11) |
                               (df["month"] == 1)).astype(int)

    # Lag features (grouped by store × product)
    grp = df.groupby(["Store_ID", "Product_ID"])["Units_Sold"]
    df["units_sold_lag_1"]  = grp.shift(1)
    df["units_sold_lag_7"]  = grp.shift(7)
    df["units_sold_lag_14"] = grp.shift(14)

    # Rolling averages
    df["rolling_mean_7"]  = grp.transform(
        lambda x: x.shift(1).rolling(7,  min_periods=1).mean())
    df["rolling_mean_30"] = grp.transform(
        lambda x: x.shift(1).rolling(30, min_periods=1).mean())

    # Fill NaN introduced by lags with group median then global median
    lag_cols = ["units_sold_lag_1", "units_sold_lag_7", "units_sold_lag_14",
                "rolling_mean_7", "rolling_mean_30"]
    for col in lag_cols:
        df[col] = df[col].fillna(
            df.groupby(["Store_ID", "Product_ID"])[col].transform("median")
        )
        df[col] = df[col].fillna(df[col].median())

    return df


# ── Encoding & Scaling ──────────────────────────────────────────────────────
def encode_and_scale(df: pd.DataFrame,
                     fit: bool = True,
                     encoders: dict = None,
                     scaler: StandardScaler = None):
    """
    Encode categorical columns and scale numerical columns.
    Returns (processed_df, encoders_dict, scaler).
    If fit=True, new encoders/scaler are fitted; otherwise existing ones are used.
    """
    df = df.copy()

    if fit:
        encoders = {}
        for col in CAT_COLS:
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col].astype(str))
            encoders[col] = le

        scaler = StandardScaler()
        df[NUM_COLS] = scaler.fit_transform(df[NUM_COLS])
        joblib.dump(encoders, ENCODER_PATH)
        joblib.dump(scaler,   SCALER_PATH)
    else:
        for col in CAT_COLS:
            le = encoders[col]
            df[col] = df[col].astype(str).apply(
                lambda x: x if x in le.classes_ else le.classes_[0]
            )
            df[col] = le.transform(df[col])
        df[NUM_COLS] = scaler.transform(df[NUM_COLS])

    return df, encoders, scaler


def load_and_preprocess(path: str = DATASET_PATH):
    """Full pipeline: load → engineer → encode → scale. Returns X, y, encoders, scaler."""
    df = load_raw_data(path)
    df = engineer_features(df)
    df, encoders, scaler = encode_and_scale(df, fit=True)

    available = [c for c in FEATURE_COLS if c in df.columns]
    X = df[available].values
    y = df[TARGET_COL].values
    return X, y, encoders, scaler, available


# ── Single-sample Preprocessing (for prediction API) ───────────────────────
def preprocess_input(input_dict: dict, encoders: dict, scaler: StandardScaler,
                     feature_cols: list) -> np.ndarray:
    """
    Transform a single prediction request (dict) into the feature vector
    expected by the trained model. Input keys should use safe underscored names.
    """
    df = pd.DataFrame([input_dict])

    date_val = pd.to_datetime(input_dict.get("Date", pd.Timestamp.now()))
    df["Date"]              = date_val
    df["day"]               = date_val.day
    df["month"]             = date_val.month
    df["year"]              = date_val.year
    df["weekday"]           = date_val.weekday()
    df["is_weekend"]        = int(date_val.weekday() >= 5)
    df["quarter"]           = date_val.quarter
    df["is_holiday_season"] = int(date_val.month in [11, 12, 1])

    # Default lag / rolling features
    ref = float(input_dict.get("Inventory_Level", 50))
    for lag_col in ["units_sold_lag_1", "units_sold_lag_7", "units_sold_lag_14",
                    "rolling_mean_7", "rolling_mean_30"]:
        df[lag_col] = float(input_dict.get(lag_col, ref))

    # Encode categoricals
    for col in CAT_COLS:
        if col in df.columns:
            le = encoders[col]
            val = str(df[col].iloc[0])
            val = val if val in le.classes_ else le.classes_[0]
            df[col] = le.transform([val])

    # Scale numericals
    for col in NUM_COLS:
        if col not in df.columns:
            df[col] = 0.0
    df[NUM_COLS] = scaler.transform(df[NUM_COLS])

    X = df[[c for c in feature_cols if c in df.columns]].values
    return X
