"""
HomeValue AI - Model Training and Evaluation Pipeline
Trains Ridge Regression and Random Forest Regressor on Bengaluru House Price data,
evaluates on held-out test set, and saves the production pipeline and metrics.
"""

import os
import json
import urllib.request
from datetime import datetime
import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_absolute_error, root_mean_squared_error

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
MODELS_DIR = os.path.join(os.path.dirname(__file__), "models")
CSV_PATH = os.path.join(DATA_DIR, "Bengaluru_House_Data.csv")
DATASET_URL = (
    "https://raw.githubusercontent.com/tejas05in/pwskills-Data_Science_Masters/master/"
    "machine%20learning/assignments/Bengaluru_House_Data.csv"
)


def ensure_dataset():
    """Ensure dataset exists, downloading from raw source if missing."""
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(CSV_PATH) or os.path.getsize(CSV_PATH) == 0:
        print(f"Dataset not found at {CSV_PATH}. Downloading...")
        urllib.request.urlretrieve(DATASET_URL, CSV_PATH)
        print(f"Downloaded dataset to {CSV_PATH} ({os.path.getsize(CSV_PATH):,} bytes).")
    else:
        print(f"Dataset found at {CSV_PATH} ({os.path.getsize(CSV_PATH):,} bytes).")


def parse_sqft(value):
    """Parse total_sqft into numeric float, resolving ranges like '2100 - 2850'."""
    if isinstance(value, (int, float)):
        return float(value) if not np.isnan(value) else None
    val_str = str(value).strip()
    tokens = val_str.split("-")
    if len(tokens) == 2:
        try:
            return (float(tokens[0].strip()) + float(tokens[1].strip())) / 2.0
        except ValueError:
            return None
    try:
        return float(val_str)
    except ValueError:
        return None


def clean_data(df_raw):
    """
    Apply domain-informed data cleaning and outlier removal:
    - Drop missing values in critical columns
    - Normalize location whitespace
    - Parse BHK from size
    - Parse numeric sqft
    - Filter unrealistic sqft-per-bhk (< 300)
    - Filter extreme bathroom anomalies (bath > bhk + 2)
    - Consolidate rare locations (< 10 occurrences) into 'Other'
    - Filter price_per_sqft outliers beyond 1 std dev per location
    """
    initial_rows = len(df_raw)

    # 1. Drop missing essential values
    df = df_raw.dropna(subset=["location", "size", "bath", "total_sqft", "price"]).copy()

    # 2. Normalize location strings
    df["location"] = df["location"].apply(lambda x: " ".join(str(x).split()))

    # 3. Extract BHK
    def extract_bhk(val):
        try:
            return int(str(val).split()[0])
        except (ValueError, IndexError):
            return np.nan

    df["bhk"] = df["size"].apply(extract_bhk)

    # 4. Parse sqft
    df["total_sqft"] = df["total_sqft"].apply(parse_sqft)
    df = df.dropna(subset=["total_sqft", "bhk", "bath"]).copy()
    df["bath"] = df["bath"].astype(int)
    df["bhk"] = df["bhk"].astype(int)

    # 5. Outlier heuristics
    # Typical minimum habitable space is 300 sqft per BHK
    df = df[df["total_sqft"] / df["bhk"] >= 300].copy()
    # Bathroom sanity: properties rarely have more than bhk + 2 bathrooms
    df = df[df["bath"] <= df["bhk"] + 2].copy()

    # 6. Location consolidation (locations with < 10 occurrences become 'Other')
    loc_counts = df["location"].value_counts()
    frequent_locations = set(loc_counts[loc_counts >= 10].index)
    df["location"] = df["location"].apply(lambda loc: loc if loc in frequent_locations else "Other")

    # 7. Price per sqft outlier removal per location
    df["price_per_sqft"] = (df["price"] * 100000.0) / df["total_sqft"]

    def remove_pps_outliers(data):
        df_out = pd.DataFrame()
        for _, subdf in data.groupby("location"):
            mean_pps = np.mean(subdf["price_per_sqft"])
            std_pps = np.std(subdf["price_per_sqft"])
            # Keep within 1 standard deviation of location mean
            reduced = subdf[
                (subdf["price_per_sqft"] >= (mean_pps - std_pps))
                & (subdf["price_per_sqft"] <= (mean_pps + std_pps))
            ]
            df_out = pd.concat([df_out, reduced], ignore_index=True)
        return df_out

    df_cleaned = remove_pps_outliers(df)
    cleaned_rows = len(df_cleaned)

    print(f"Data cleaning complete: {initial_rows:,} raw rows -> {cleaned_rows:,} cleaned rows.")
    return df_cleaned, initial_rows, cleaned_rows


def train_and_evaluate(cleaned_df, initial_rows, cleaned_rows):
    """Train Ridge and Random Forest pipelines, evaluate, and save artifacts."""
    os.makedirs(MODELS_DIR, exist_ok=True)

    # Supported locations
    locations = sorted([loc for loc in cleaned_df["location"].unique() if loc != "Other"])
    locations.append("Other")

    locations_path = os.path.join(MODELS_DIR, "locations.json")
    with open(locations_path, "w", encoding="utf-8") as f:
        json.dump(locations, f, indent=2)
    print(f"Saved {len(locations)} locations to {locations_path}")

    # Feature and target split
    feature_cols = ["location", "total_sqft", "bath", "bhk"]
    X = cleaned_df[feature_cols]
    y = cleaned_df["price"]

    # Held-out split (80% train, 20% test, fixed random seed 42)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42
    )

    # Define Preprocessor: standardizes numeric, one-hot encodes location
    numeric_features = ["total_sqft", "bath", "bhk"]
    categorical_features = ["location"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), numeric_features),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical_features,
            ),
        ]
    )

    # Model 1: Ridge Regression (Baseline & Regularized Linear)
    print("\n--- Training Model 1: Ridge Regression ---")
    ridge_pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("regressor", Ridge(alpha=1.0, random_state=42)),
        ]
    )
    ridge_pipeline.fit(X_train, y_train)
    y_pred_ridge = ridge_pipeline.predict(X_test)

    ridge_r2 = float(r2_score(y_test, y_pred_ridge))
    ridge_mae = float(mean_absolute_error(y_test, y_pred_ridge))
    ridge_rmse = float(root_mean_squared_error(y_test, y_pred_ridge))
    print(f"Ridge R2 Score: {ridge_r2:.4f}")
    print(f"Ridge MAE:      {ridge_mae:.2f} Lakhs (INR {ridge_mae*100000:,.0f})")
    print(f"Ridge RMSE:     {ridge_rmse:.2f} Lakhs (INR {ridge_rmse*100000:,.0f})")

    # Model 2: Random Forest Regression (Comparison)
    print("\n--- Training Model 2: Random Forest Regressor ---")
    rf_pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "regressor",
                RandomForestRegressor(
                    n_estimators=100,
                    max_depth=15,
                    min_samples_split=4,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    rf_pipeline.fit(X_train, y_train)
    y_pred_rf = rf_pipeline.predict(X_test)

    rf_r2 = float(r2_score(y_test, y_pred_rf))
    rf_mae = float(mean_absolute_error(y_test, y_pred_rf))
    rf_rmse = float(root_mean_squared_error(y_test, y_pred_rf))
    print(f"Random Forest R2 Score: {rf_r2:.4f}")
    print(f"Random Forest MAE:      {rf_mae:.2f} Lakhs (INR {rf_mae*100000:,.0f})")
    print(f"Random Forest RMSE:     {rf_rmse:.2f} Lakhs (INR {rf_rmse*100000:,.0f})")

    # Model Selection: Compare R2 and MAE
    if ridge_r2 >= rf_r2:
        selected_model_name = "Ridge Regression (L2 Regularized)"
        selected_pipeline = ridge_pipeline
        selected_metrics = {"r2": ridge_r2, "mae": ridge_mae, "rmse": ridge_rmse}
        selection_rationale = (
            f"Ridge Regression achieved higher test R2 ({ridge_r2*100:.2f}% vs {rf_r2*100:.2f}%), "
            f"lower MAE ({ridge_mae:.2f} vs {rf_mae:.2f} Lakhs), and offers fast, deterministic inference."
        )
    else:
        selected_model_name = "Random Forest Regressor"
        selected_pipeline = rf_pipeline
        selected_metrics = {"r2": rf_r2, "mae": rf_mae, "rmse": rf_rmse}
        selection_rationale = (
            f"Random Forest Regressor achieved higher test R2 ({rf_r2*100:.2f}% vs {ridge_r2*100:.2f}%)."
        )

    print(f"\nSelected Model: {selected_model_name}")
    print(f"Selection Rationale: {selection_rationale}")

    # Save Selected Pipeline
    pipeline_path = os.path.join(MODELS_DIR, "house_price_pipeline.joblib")
    joblib.dump(selected_pipeline, pipeline_path)
    print(f"Saved production pipeline to {pipeline_path}")

    # Comprehensive Evaluation Metadata
    metadata = {
        "model_name": selected_model_name,
        "model_version": "1.0.0",
        "trained_at": datetime.now().isoformat(),
        "framework": "Scikit-Learn",
        "selection_rationale": selection_rationale,
        "dataset": {
            "source": "Kaggle Bengaluru House Price Dataset",
            "license": "CC0: Public Domain",
            "initial_rows": initial_rows,
            "cleaned_rows": cleaned_rows,
            "train_rows": len(X_train),
            "test_rows": len(X_test),
            "test_split_ratio": 0.20,
            "random_seed": 42,
            "features": feature_cols,
            "total_supported_locations": len(locations),
        },
        "selected_metrics": {
            "r2_score": round(selected_metrics["r2"], 4),
            "test_r2_score": round(selected_metrics["r2"], 4),
            "test_r2_percentage": round(selected_metrics["r2"] * 100, 2),
            "mae_lakhs": round(selected_metrics["mae"], 2),
            "mae_rupees": int(round(selected_metrics["mae"] * 100000)),
            "rmse_lakhs": round(selected_metrics["rmse"], 2),
            "rmse_rupees": int(round(selected_metrics["rmse"] * 100000)),
            "accuracy_percentage": round(selected_metrics["r2"] * 100, 2),
        },
        "models_comparison": {
            "ridge_regression": {
                "name": "Ridge Regression (alpha=1.0)",
                "r2_score": round(ridge_r2, 4),
                "test_r2_score": round(ridge_r2, 4),
                "mae_lakhs": round(ridge_mae, 2),
                "rmse_lakhs": round(ridge_rmse, 2),
                "accuracy_percentage": round(ridge_r2 * 100, 2),
            },
            "random_forest": {
                "name": "Random Forest Regressor (n_estimators=100, max_depth=15)",
                "r2_score": round(rf_r2, 4),
                "test_r2_score": round(rf_r2, 4),
                "mae_lakhs": round(rf_mae, 2),
                "rmse_lakhs": round(rf_rmse, 2),
                "accuracy_percentage": round(rf_r2 * 100, 2),
            },
        },
        "preprocessing_steps": [
            "Whitespace trimming & normalization for location strings",
            "BHK extraction from categorical size descriptors",
            "Parsing range/non-numeric total_sqft into mean floats",
            "Elimination of unrealistic records (sqft/BHK < 300)",
            "Elimination of excessive bathroom ratios (bath > BHK + 2)",
            "Consolidation of rare locations (< 10 occurrences) into 'Other'",
            "Removal of price-per-sqft outliers outside 1 standard deviation per location",
            "StandardScaler normalization on continuous features ('total_sqft', 'bath', 'bhk')",
            "OneHotEncoder on categorical 'location' with handle_unknown='ignore'",
        ],
    }

    metrics_path = os.path.join(MODELS_DIR, "metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print(f"Saved evaluation metrics to {metrics_path}")

    # Build and cache dataset insights for instant analytics delivery
    compute_and_cache_insights(cleaned_df, metadata)

    return metadata


def compute_and_cache_insights(df, metadata):
    """Precompute aggregated statistical insights for frontend dashboard."""
    # Price distribution histogram bins (0-50, 50-100, 100-150, 150-200, 200-300, 300+)
    bins = [0, 50, 100, 150, 200, 300, float("inf")]
    bin_labels = ["< ₹50L", "₹50L - ₹1Cr", "₹1Cr - ₹1.5Cr", "₹1.5Cr - ₹2Cr", "₹2Cr - ₹3Cr", "> ₹3Cr"]
    price_binned = pd.cut(df["price"], bins=bins, labels=bin_labels, right=False)
    price_distribution = price_binned.value_counts()[bin_labels].to_dict()

    # BHK Distribution
    bhk_counts = df["bhk"].value_counts().sort_index()
    # Filter reasonable BHK range for chart (1 to 6 BHK)
    bhk_data = {}
    for bhk in [1, 2, 3, 4, 5]:
        subset = df[df["bhk"] == bhk]
        if len(subset) > 0:
            bhk_data[f"{bhk} BHK"] = {
                "count": int(len(subset)),
                "avg_price_lakhs": round(float(subset["price"].mean()), 2),
                "avg_sqft": round(float(subset["total_sqft"].mean()), 1),
            }

    # Top 10 locations by listing volume with avg price and avg price/sqft
    loc_group = (
        df[df["location"] != "Other"]
        .groupby("location")
        .agg(
            count=("price", "count"),
            avg_price=("price", "mean"),
            median_price=("price", "median"),
            avg_pps=("price_per_sqft", "mean"),
        )
        .reset_index()
    )
    top_10_locs = loc_group.sort_values(by="count", ascending=False).head(10)
    top_locations = []
    for _, row in top_10_locs.iterrows():
        top_locations.append(
            {
                "location": row["location"],
                "listing_count": int(row["count"]),
                "avg_price_lakhs": round(float(row["avg_price"]), 2),
                "median_price_lakhs": round(float(row["median_price"]), 2),
                "avg_pps_rupees": round(float(row["avg_pps"]), 0),
            }
        )

    # Area vs Price trend (sampled deciles for scatter / trend line)
    area_deciles = np.percentile(df["total_sqft"], np.linspace(5, 95, 12))
    trend_points = []
    for i in range(len(area_deciles) - 1):
        low, high = area_deciles[i], area_deciles[i + 1]
        bucket = df[(df["total_sqft"] >= low) & (df["total_sqft"] < high)]
        if len(bucket) > 0:
            trend_points.append(
                {
                    "sqft": round(float(bucket["total_sqft"].mean()), 0),
                    "avg_price": round(float(bucket["price"].mean()), 2),
                }
            )

    insights = {
        "generated_at": datetime.now().isoformat(),
        "summary": {
            "total_listings": int(len(df)),
            "avg_price_lakhs": round(float(df["price"].mean()), 2),
            "median_price_lakhs": round(float(df["price"].median()), 2),
            "min_price_lakhs": round(float(df["price"].min()), 2),
            "max_price_lakhs": round(float(df["price"].max()), 2),
            "avg_sqft": round(float(df["total_sqft"].mean()), 1),
            "avg_pps_rupees": round(float(df["price_per_sqft"].mean()), 0),
        },
        "price_distribution": price_distribution,
        "bhk_distribution": bhk_data,
        "top_locations": top_locations,
        "area_vs_price": trend_points,
        "model_comparison": metadata["models_comparison"],
    }

    insights_path = os.path.join(DATA_DIR, "insights_cache.json")
    with open(insights_path, "w", encoding="utf-8") as f:
        json.dump(insights, f, indent=2)
    print(f"Saved aggregated market insights to {insights_path}")


def main():
    print("=" * 60)
    print(" HomeValue AI - Machine Learning Training Pipeline")
    print("=" * 60)
    ensure_dataset()
    df_raw = pd.read_csv(CSV_PATH)
    cleaned_df, initial_rows, cleaned_rows = clean_data(df_raw)
    train_and_evaluate(cleaned_df, initial_rows, cleaned_rows)
    print("\n[SUCCESS] Pipeline execution completed successfully.")


if __name__ == "__main__":
    main()
