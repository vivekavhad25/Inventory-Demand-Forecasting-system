"""
utils/visualization.py
Compute chart-ready payloads from the dataset for the Flask API routes.
"""

import pandas as pd
import numpy as np
import os

BASE_DIR     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET_PATH = os.path.join(BASE_DIR, "dataset", "retail_store_inventory.csv")

_df_cache = None

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _get_df() -> pd.DataFrame:
    global _df_cache
    if _df_cache is None:
        df = pd.read_csv(DATASET_PATH, parse_dates=["Date"])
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
        _df_cache = df
    return _df_cache





# ── Dashboard ──────────────────────────────────────────────────────────────
def get_dashboard_data() -> dict:
    df = _get_df()

    total_sales     = int(df["Units_Sold"].sum())
    total_inventory = int(df["Inventory_Level"].sum())
    avg_price       = round(float(df["Price"].mean()), 2)

    # Low stock: current inventory < 1× forecasted demand
    latest = df.sort_values("Date").groupby(["Store_ID", "Product_ID"]).last().reset_index()
    low_stock_count = int((latest["Inventory_Level"] < latest["Demand_Forecast"]).sum())

    # Monthly sales trend (all years)
    df["month"]        = df["Date"].dt.month
    monthly            = df.groupby("month")["Units_Sold"].sum()
    monthly_sales      = [int(monthly.get(m, 0)) for m in range(1, 13)]

    # Category-wise total sales
    cat_sales = df.groupby("Category")["Units_Sold"].sum().to_dict()

    # Region-wise total sales
    region_sales = df.groupby("Region")["Units_Sold"].sum().to_dict()

    # Top 5 products by units sold
    top_prods = (
        df.groupby("Product_ID")["Units_Sold"]
          .sum()
          .sort_values(ascending=False)
          .head(5)
          .reset_index()
          .rename(columns={"Product_ID": "product", "Units_Sold": "units"})
    )
    top_products = top_prods.to_dict(orient="records")

    # Low stock alerts
    low_stock_df = latest[latest["Inventory_Level"] < latest["Demand_Forecast"]].head(10)
    low_stock_alerts = low_stock_df[["Store_ID", "Product_ID", "Inventory_Level",
                                      "Demand_Forecast"]].to_dict(orient="records")

    return {
        "total_sales":       total_sales,
        "total_inventory":   total_inventory,
        "avg_price":         avg_price,
        "low_stock_count":   low_stock_count,
        "monthly_sales":     monthly_sales,
        "month_labels":      MONTH_NAMES,
        "category_sales":    cat_sales,
        "region_sales":      region_sales,
        "top_products":      top_products,
        "low_stock_alerts":  low_stock_alerts,
    }


# ── Analytics ──────────────────────────────────────────────────────────────
def get_analytics_data() -> dict:
    df = _get_df()
    df["month"]   = df["Date"].dt.month
    df["quarter"] = df["Date"].dt.quarter

    # Monthly sales trend
    monthly_trend = df.groupby("month")["Units_Sold"].sum()
    monthly_vals  = [int(monthly_trend.get(m, 0)) for m in range(1, 13)]

    # Seasonal (quarterly) demand
    seasonal = df.groupby("quarter")["Units_Sold"].sum().to_dict()
    seasonal_vals = [int(seasonal.get(q, 0)) for q in range(1, 5)]

    # Category performance
    cat_perf = df.groupby("Category")["Units_Sold"].sum().to_dict()

    # Region performance
    region_perf = df.groupby("Region")["Units_Sold"].sum().to_dict()

    # Promotion impact
    promo_impact = df.groupby("Holiday_Promotion")["Units_Sold"].mean().to_dict()
    promo_labels = ["No Promotion", "With Promotion"]
    promo_vals   = [round(promo_impact.get(0, 0), 1),
                    round(promo_impact.get(1, 0), 1)]

    # Weather impact
    weather_impact = df.groupby("Weather_Condition")["Units_Sold"].mean().round(1).to_dict()

    # Competitor pricing impact (binned)
    df["price_diff"] = df["Price"] - df["Competitor_Pricing"]
    bins  = pd.cut(df["price_diff"], bins=5)
    comp  = df.groupby(bins)["Units_Sold"].mean().round(1)
    comp_labels = [str(interval) for interval in comp.index]
    comp_vals   = [round(v, 1) for v in comp.values]

    # Discount impact
    disc_impact = df.groupby("Discount")["Units_Sold"].mean().round(1).to_dict()
    disc_labels = sorted(disc_impact.keys())
    disc_vals   = [disc_impact[k] for k in disc_labels]

    return {
        "month_labels":     MONTH_NAMES,
        "monthly_trend":    monthly_vals,
        "seasonal_labels":  ["Q1 (Jan-Mar)", "Q2 (Apr-Jun)", "Q3 (Jul-Sep)", "Q4 (Oct-Dec)"],
        "seasonal_vals":    seasonal_vals,
        "category_perf":    cat_perf,
        "region_perf":      region_perf,
        "promo_labels":     promo_labels,
        "promo_vals":       promo_vals,
        "weather_impact":   weather_impact,
        "comp_labels":      comp_labels,
        "comp_vals":        comp_vals,
        "disc_labels":      [str(d) + "%" for d in disc_labels],
        "disc_vals":        disc_vals,
    }


# ── Inventory Insights ─────────────────────────────────────────────────────
def get_inventory_data() -> dict:
    df = _get_df()
    latest = df.sort_values("Date").groupby(["Store_ID", "Product_ID"]).last().reset_index()

    latest["stockout_risk"]  = latest["Inventory_Level"] - latest["Demand_Forecast"]
    latest["turnover"]       = (latest["Units_Sold"] /
                                latest["Inventory_Level"].replace(0, 1)).round(3)

    # Low stock (inventory < demand forecast)
    low_stock = (
        latest[latest["stockout_risk"] < 0]
        .sort_values("stockout_risk")
        .head(15)
        [["Store_ID", "Product_ID", "Category", "Inventory_Level",
          "Demand_Forecast", "stockout_risk"]]
        .to_dict(orient="records")
    )

    # Overstock (inventory > 2× demand forecast)
    overstock = (
        latest[latest["Inventory_Level"] > latest["Demand_Forecast"] * 2]
        .sort_values("Inventory_Level", ascending=False)
        .head(15)
        [["Store_ID", "Product_ID", "Category", "Inventory_Level",
          "Demand_Forecast", "stockout_risk"]]
        .to_dict(orient="records")
    )

    # Overall health
    total          = len(latest)
    healthy        = int(((latest["stockout_risk"] >= 0) &
                          (latest["Inventory_Level"] <= latest["Demand_Forecast"] * 2)).sum())
    low_stock_n    = int((latest["stockout_risk"] < 0).sum())
    overstock_n    = int((latest["Inventory_Level"] > latest["Demand_Forecast"] * 2).sum())

    health_pct = round(healthy / total * 100, 1) if total > 0 else 0

    # Reorder suggestions
    reorder = (
        latest[latest["stockout_risk"] < 20]
        .sort_values("stockout_risk")
        .head(10)
    )
    reorder_suggestions = []
    for _, row in reorder.iterrows():
        qty = max(0, int(row["Demand_Forecast"] * 1.5 - row["Inventory_Level"]))
        reorder_suggestions.append({
            "store":       row["Store_ID"],
            "product":     row["Product_ID"],
            "category":    row["Category"],
            "current_inv": int(row["Inventory_Level"]),
            "forecast":    int(row["Demand_Forecast"]),
            "reorder_qty": qty,
        })

    return {
        "low_stock":           low_stock,
        "overstock":           overstock,
        "health_pct":          health_pct,
        "total_skus":          total,
        "healthy_skus":        healthy,
        "low_stock_count":     low_stock_n,
        "overstock_count":     overstock_n,
        "reorder_suggestions": reorder_suggestions,
    }
