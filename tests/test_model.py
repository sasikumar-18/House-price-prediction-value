"""
Unit and integration tests for HomeValue AI Machine Learning Pipeline.
Tests artifact presence, pipeline loading, inference types, positivity, and metadata.
"""

import json
import pytest
import joblib
import pandas as pd
from config import Config


def test_model_artifact_exists():
    """Verify that the trained model pipeline file exists on disk."""
    assert Config.MODEL_PATH.exists(), f"Model artifact not found at {Config.MODEL_PATH}"


def test_locations_artifact_exists():
    """Verify that locations.json exists and has expected content."""
    assert Config.LOCATIONS_PATH.exists(), f"Locations artifact not found at {Config.LOCATIONS_PATH}"
    with open(Config.LOCATIONS_PATH, "r", encoding="utf-8") as f:
        locations = json.load(f)
    assert isinstance(locations, list)
    assert len(locations) >= 100, "Expected at least 100 supported locations"
    assert "Whitefield" in locations
    assert "Electronic City" in locations
    assert "Other" in locations


def test_metrics_artifact_exists():
    """Verify that metrics.json exists and contains genuine model evaluation data."""
    assert Config.METRICS_PATH.exists(), f"Metrics artifact not found at {Config.METRICS_PATH}"
    with open(Config.METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    assert "selected_metrics" in metrics
    assert "models_comparison" in metrics
    assert "r2_score" in metrics["selected_metrics"]
    assert metrics["selected_metrics"]["r2_score"] > 0.50
    assert metrics["selected_metrics"]["mae_lakhs"] > 0
    assert metrics["selected_metrics"]["rmse_lakhs"] > 0


def test_pipeline_loading_and_inference():
    """Verify loading joblib pipeline and generating valid positive prediction."""
    pipeline = joblib.load(Config.MODEL_PATH)
    sample_df = pd.DataFrame([
        {
            "location": "Whitefield",
            "total_sqft": 1500.0,
            "bath": 2,
            "bhk": 3,
        }
    ])
    pred = pipeline.predict(sample_df)
    assert len(pred) == 1
    assert isinstance(pred[0], (float, int))
    assert pred[0] > 0, f"Predicted price should be positive, got {pred[0]}"


def test_pipeline_handles_unseen_location():
    """Verify pipeline gracefully handles rare/other location without crashing."""
    pipeline = joblib.load(Config.MODEL_PATH)
    sample_df = pd.DataFrame([
        {
            "location": "Other",
            "total_sqft": 1200.0,
            "bath": 2,
            "bhk": 2,
        }
    ])
    pred = pipeline.predict(sample_df)
    assert len(pred) == 1
    assert pred[0] > 0


def test_pipeline_monotonicity_sanity():
    """Sanity check: Larger house in same location with same BHK/bath should generally cost more."""
    pipeline = joblib.load(Config.MODEL_PATH)
    small_df = pd.DataFrame([{"location": "Whitefield", "total_sqft": 1000.0, "bath": 2, "bhk": 2}])
    large_df = pd.DataFrame([{"location": "Whitefield", "total_sqft": 2500.0, "bath": 2, "bhk": 2}])
    pred_small = pipeline.predict(small_df)[0]
    pred_large = pipeline.predict(large_df)[0]
    assert pred_large > pred_small, f"Larger property ({pred_large}) should cost more than smaller ({pred_small})"

