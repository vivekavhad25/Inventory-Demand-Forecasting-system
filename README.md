# AI-Powered Inventory Demand Forecasting System

This project is a comprehensive Machine Learning and Flask-based web application designed to forecast inventory demand for retail stores. By analyzing historical sales data, seasonal trends, and external factors like weather and competitor pricing, the system helps inventory managers make data-driven restocking decisions to prevent stockouts and overstocking.

---

## 1. The Dataset
### What dataset is used?
The project utilizes a custom retail dataset located at `dataset/retail_store_inventory.csv`. It contains historical, daily transactional records for various products across multiple retail store branches.

### What features are contained in the raw dataset?
The original dataset includes the following columns:
* `Date`: The specific day of the record.
* `Store ID` & `Product ID`: Unique identifiers for stores and products.
* `Category` & `Region`: The product's category (e.g., Electronics, Clothing) and the store's geographical location.
* `Inventory Level`: Current stock available.
* `Units Sold`: The actual demand/sales for that day. *(This is our Target Variable)*
* `Units Ordered`: Replenishment orders placed.
* `Price`, `Discount`, & `Competitor Pricing`: Financial metrics affecting sales.
* `Weather Condition`: External environmental factor (e.g., Sunny, Rainy).
* `Holiday/Promotion` & `Seasonality`: Temporal factors affecting consumer buying behavior.

### How many values in the dataset?
The dataset contains thousands of continuous daily records spanning multiple products and stores over time, ensuring enough volume for the machine learning models to capture long-term trends and seasonal fluctuations.

---

## 2. Data Cleaning & Preprocessing
Data preparation is handled by the `utils/preprocessing.py` script. The process occurs in several rigorous steps:

1. **Cleaning**: Column names are sanitized (spaces replaced with underscores). Rows with missing crucial data are dropped, and records where `Units_Sold <= 0` are filtered out to focus the model on active selling days.
2. **Sorting**: Data is strictly sorted by `Store_ID`, `Product_ID`, and `Date` to preserve chronological order, which is critical for time-series forecasting.
3. **Feature Engineering (Time Extraction)**: The raw `Date` is broken down into mathematical features: `day`, `month`, `year`, `weekday`, `quarter`, and binary flags like `is_weekend` and `is_holiday_season`.
4. **Lag & Rolling Features**: To give the model a sense of "history", the pipeline calculates:
   * **Lags**: Sales from 1 day ago (`lag_1`), 7 days ago (`lag_7`), and 14 days ago (`lag_14`).
   * **Rolling Averages**: The average sales over the last 7 and 30 days.
   * *Missing lags (e.g., the very first day of sales) are filled using product-specific medians.*
5. **Encoding**: Categorical text (like "Sunny" or "Electronics") is converted into numbers using Scikit-Learn's `LabelEncoder`.
6. **Scaling**: Large numerical values (like Inventory or Price) are compressed to a standard mathematical scale using `StandardScaler` so that high-value columns don't unfairly bias the model.

### Which features are selected for prediction?
After engineering, the model relies on the following 24 feature columns to predict the outcome:
`Store_ID`, `Product_ID`, `Category`, `Region`, `Inventory_Level`, `Units_Ordered`, `Price`, `Discount`, `Weather_Condition`, `Holiday_Promotion`, `Competitor_Pricing`, `Seasonality`, `day`, `month`, `year`, `weekday`, `is_weekend`, `quarter`, `is_holiday_season`, `units_sold_lag_1`, `units_sold_lag_7`, `units_sold_lag_14`, `rolling_mean_7`, `rolling_mean_30`.

---

## 3. Machine Learning Models
### Which models are used?
The `train_model.py` script trains and evaluates two powerful ensemble learning algorithms:
1. **RandomForestRegressor**: Uses a multitude of independent decision trees and averages their predictions.
2. **XGBoost (XGBRegressor)**: Uses gradient boosting to build sequential decision trees, where each new tree specifically tries to correct the errors made by the previous trees.

### How are they used & What features do they use?
The dataset is split into an 80% training set and a 20% testing set. The models are fed the 24 processed feature columns listed above. Based on these features (especially historical lags and pricing data), they learn the complex patterns that lead to high or low `Units_Sold`. 

When a user interacts with the web app, their input is passed through the exact same preprocessing pipeline, and the saved model predicts the future demand.

### Accuracy and Model Selection
The script evaluates both models using:
* **MAE** (Mean Absolute Error)
* **RMSE** (Root Mean Squared Error)
* **R²** (R-Squared Score)

#### Which model is best and why?
**XGBoost is consistently selected as the best model** for this project. 
* **Why?** Retail demand forecasting relies heavily on time-series patterns and complex, non-linear relationships (e.g., the exact combination of a Holiday, a Discount, and Winter weather). XGBoost's sequential boosting architecture is significantly better at capturing these subtle, interconnected patterns than Random Forest's independent trees. It generally yields a higher $R^2$ score and a lower error rate.

---

## 4. Visualizations & Dashboard
The frontend of the application relies heavily on visual data representations powered by **Chart.js**.

### Which visualizations are shown?
1. **Demand vs. Inventory Line/Bar Charts**: Overlays the predicted future demand over the coming days/weeks against the current inventory baseline.
2. **Category Distribution (Pie/Doughnut Charts)**: Shows which product categories are moving the fastest.
3. **Revenue & Performance Analytics**: Highlights top-selling products and regional performance.

### Why only these visualizations?
Inventory management is highly time-sensitive. Retail coordinators do not have time to parse through spreadsheets of raw prediction numbers. 
* The **Demand vs. Inventory** chart is the most critical because it provides an immediate, binary visual queue: *When does the red line (demand) cross above the green bar (inventory)?* This instantly tells the manager exactly **when** they will stock out and **how much** they need to order, effectively translating complex ML predictions into direct, actionable business decisions.
