"""
train_model.py
Train RandomForest + XGBoost on the retail inventory dataset and save the best model.
Run: python train_model.py
"""

import os
import sys
import joblib
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH    = os.path.join(BASE_DIR, "model.pkl")
FEATURES_PATH = os.path.join(BASE_DIR, "feature_cols.pkl")

def evaluate(name: str, y_true, y_pred):
    mae  = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2   = r2_score(y_true, y_pred)
    print(f"\n{'='*50}")
    print(f"  {name}")
    print(f"  MAE  : {mae:.2f}")
    print(f"  RMSE : {rmse:.2f}")
    print(f"  R2   : {r2:.4f}")
    print(f"{'='*50}")
    return mae, rmse, r2

def main():
    print("=" * 60)
    print("  AI Inventory Forecasting - Model Training")
    print("=" * 60)

    # 1. Preprocess
    from utils.preprocessing import load_and_preprocess
    dataset_path = os.path.join(BASE_DIR, "dataset", "retail_store_inventory.csv")
    if not os.path.exists(dataset_path):
        sys.exit(f"[ERROR] Dataset not found at {dataset_path}.")

    print("\n[1/4] Loading and preprocessing data ...")
    X, y, encoders, scaler, feature_cols = load_and_preprocess(dataset_path)
    print(f"      Feature matrix shape : {X.shape}")
    print(f"      Target shape         : {y.shape}")
    joblib.dump(feature_cols, FEATURES_PATH)

    # 2. Train / Test split
    print("\n[2/4] Splitting data (80/20) ...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42)
    print(f"      Train : {X_train.shape[0]:,}  |  Test : {X_test.shape[0]:,}")

    # 3. Train models
    print("\n[3/4] Training models ...")

    print("      -> RandomForest ...")
    rf = RandomForestRegressor(
        n_estimators=150,
        max_depth=18,
        min_samples_leaf=3,
        n_jobs=-1,
        random_state=42,
    )
    rf.fit(X_train, y_train)
    rf_pred = rf.predict(X_test)
    rf_mae, rf_rmse, rf_r2 = evaluate("RandomForestRegressor", y_test, rf_pred)

    try:
        from xgboost import XGBRegressor
        print("      -> XGBoost ...")
        xgb = XGBRegressor(
            n_estimators=300,
            learning_rate=0.05,
            max_depth=7,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            n_jobs=-1,
            verbosity=0,
        )
        xgb.fit(X_train, y_train,
                eval_set=[(X_test, y_test)],
                verbose=False)
        xgb_pred = xgb.predict(X_test)
        xgb_mae, xgb_rmse, xgb_r2 = evaluate("XGBRegressor", y_test, xgb_pred)

        best_model = xgb if xgb_r2 > rf_r2 else rf
        best_name  = "XGBRegressor" if xgb_r2 > rf_r2 else "RandomForestRegressor"
    except ImportError:
        print("      [WARN] XGBoost not installed - skipping.")
        best_model = rf
        best_name  = "RandomForestRegressor"

    # 4. Save best model
    print(f"\n[4/4] Saving best model ({best_name}) -> {MODEL_PATH}")
    joblib.dump(best_model, MODEL_PATH)
    print("\n[OK] Training complete. Model saved successfully.")
    print(f"    Feature columns : {FEATURES_PATH}")
    print(f"    Encoders        : {os.path.join(BASE_DIR, 'encoders.pkl')}")
    print(f"    Scaler          : {os.path.join(BASE_DIR, 'scaler.pkl')}")


if __name__ == "__main__":
    main()
