"""
app.py  –  AI-Powered Inventory Demand Forecasting  (Flask backend)
"""

import os
import json
import joblib
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from werkzeug.utils import secure_filename

BASE_DIR       = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR    = os.path.join(BASE_DIR, "dataset")
MODEL_PATH     = os.path.join(BASE_DIR, "model.pkl")

app = Flask(__name__)
app.secret_key = "inventory_forecast_secret_2024"

# ── Helpers ────────────────────────────────────────────────────────────────

def model_is_trained() -> bool:
    return os.path.exists(MODEL_PATH)


# ── Pages ──────────────────────────────────────────────────────────────────
@app.route("/")
def dashboard():
    model_ready = model_is_trained()
    return render_template("index.html", model_ready=model_ready)


@app.route("/forecast", methods=["GET", "POST"])
def forecast():
    if not model_is_trained():
        flash("⚠️  Model not trained yet. Please train the model first.", "warning")
        return redirect(url_for("dashboard"))

    result = None
    if request.method == "POST":
        try:
            from utils.prediction import predict_demand, forecast_series

            form = request.form
            input_dict = {
                "Store_ID":           form.get("store_id", "S001"),
                "Product_ID":         form.get("product_id", "P0001"),
                "Category":           form.get("category", "Electronics"),
                "Region":             form.get("region", "North"),
                "Inventory_Level":    float(form.get("inventory_level", 100)),
                "Units_Ordered":      float(form.get("units_ordered", 50)),
                "Price":              float(form.get("price", 99.99)),
                "Discount":           float(form.get("discount", 0)),
                "Weather_Condition":  form.get("weather", "Sunny"),
                "Holiday_Promotion":  int(form.get("promotion", 0)),
                "Competitor_Pricing": float(form.get("competitor_price", 104.99)),
                "Seasonality":        form.get("seasonality", "Summer"),
                "current_inventory":  float(form.get("inventory_level", 100)),
            }

            # Calculate realistic lag features based on historical average for this product
            try:
                from utils.visualization import _get_df
                df_temp = _get_df()
                prod_sales = df_temp[df_temp["Product_ID"] == input_dict["Product_ID"]]["Units_Sold"]
                avg_sales = float(prod_sales.mean()) if not prod_sales.empty else 50.0
            except:
                avg_sales = 50.0
                
            input_dict["units_sold_lag_1"] = avg_sales
            input_dict["units_sold_lag_7"] = avg_sales
            input_dict["units_sold_lag_14"] = avg_sales
            input_dict["rolling_mean_7"] = avg_sales
            input_dict["rolling_mean_30"] = avg_sales

            days   = int(form.get("forecast_days", 30))
            pred   = predict_demand(input_dict)  # Still get single day for baseline if needed
            series = forecast_series(input_dict, days)
            
            # Calculate total demand over the selected period
            total_demand = sum(s["demand"] for s in series)

            restock_needed = max(0, int(total_demand - input_dict["Inventory_Level"]))
            action = "✅ Stock is sufficient" if restock_needed == 0 else \
                     f"🚨 Order {restock_needed} more units"

            result = {
                "prediction":       total_demand,
                "conf_low":         int(total_demand * 0.88),
                "conf_high":        int(total_demand * 1.12),
                "restock_qty":      restock_needed,
                "action":           action,
                "series":           series,
                "series_labels":    [s["date"] for s in series],
                "series_values":    [s["demand"] for s in series],
                "input":            input_dict,
                "days":             days,
                "available_stock":  int(input_dict["Inventory_Level"]),
            }
        except Exception as e:
            flash(f"Prediction error: {str(e)}", "error")

    try:
        from utils.visualization import _get_df
        df = _get_df()
        products   = sorted(df["Product_ID"].unique().tolist())
        stores     = sorted(df["Store_ID"].unique().tolist())
        categories = sorted(df["Category"].unique().tolist())
        regions    = sorted(df["Region"].unique().tolist())
        weathers   = sorted(df["Weather_Condition"].unique().tolist())
        seasons    = ["Autumn", "Spring", "Summer", "Winter"]
        
        # Product to Category mapping
        prod_cat_map = df.drop_duplicates("Product_ID").set_index("Product_ID")["Category"].to_dict()
        
        # Generate product names based on their category
        cat_items = {
            "Electronics": ["Laptop", "Smartphone", "Tablet", "Monitor", "Headphones"],
            "Clothing":    ["T-Shirt", "Jeans", "Jacket", "Sneakers", "Sweater"],
            "Groceries":   ["Organic Rice", "Olive Oil", "Pasta", "Cereal", "Coffee Beans"],
            "Toys":        ["Action Figure", "Board Game", "Lego Set", "Doll", "RC Car"],
            "Furniture":   ["Office Desk", "Ergonomic Chair", "Bookshelf", "Dining Table", "Sofa"]
        }
        cat_counts = {}
        prod_name_map = {}
        for p in products:
            cat = prod_cat_map.get(p, "Electronics")
            items = cat_items.get(cat, [f"Item {p}"])
            count = cat_counts.get(cat, 0)
            name = items[count % len(items)]
            cat_counts[cat] = count + 1
            prod_name_map[p] = f"{p} ({name})"
            
    except Exception as e:
        products   = [f"P{i:04d}" for i in range(1, 51)]
        stores     = ["S001", "S002", "S003", "S004", "S005"]
        categories = ["Clothing", "Electronics", "Furniture", "Groceries", "Toys"]
        regions    = ["East", "North", "South", "West"]
        weathers   = ["Cloudy", "Rainy", "Snowy", "Sunny"]
        seasons    = ["Autumn", "Spring", "Summer", "Winter"]
        prod_cat_map = {}
        prod_name_map = {p: f"{p} (Product)" for p in products}

    return render_template("forecast.html",
                           result=result,
                           products=products,
                           stores=stores,
                           categories=categories,
                           regions=regions,
                           weathers=weathers,
                           seasons=seasons,
                           prod_cat_map=prod_cat_map,
                           prod_name_map=prod_name_map)


@app.route("/analytics")
def analytics():
    return render_template("analytics.html")


@app.route("/inventory")
def inventory():
    return render_template("inventory.html")




# ── JSON API ───────────────────────────────────────────────────────────────
@app.route("/api/dashboard-data")
def api_dashboard():
    try:
        from utils.visualization import get_dashboard_data
        return jsonify(get_dashboard_data())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/analytics-data")
def api_analytics():
    try:
        from utils.visualization import get_analytics_data
        return jsonify(get_analytics_data())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/inventory-data")
def api_inventory():
    try:
        from utils.visualization import get_inventory_data
        return jsonify(get_inventory_data())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Run ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    os.makedirs(DATASET_DIR, exist_ok=True)
    print("\n" + "=" * 60)
    print("  AI Inventory Forecasting  -  Starting Flask Server")
    print("=" * 60)
    print(f"  Model trained  : {'Yes' if model_is_trained() else 'No (run train_model.py)'}")
    print(f"  Open browser   : http://127.0.0.1:5000")
    print("=" * 60 + "\n")
    app.run(debug=True, port=5000)
