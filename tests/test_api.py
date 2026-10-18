"""
Functional and integration tests for HomeValue AI Flask REST API.
Tests all endpoints, input validations, error handling, persistence, and exports.
"""

import json
import pytest
from app import create_app
from database import init_db, clear_all_history


@pytest.fixture
def client():
    """Create test client with isolated database setup."""
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        with app.app_context():
            init_db()
        yield client


def test_health_check(client):
    """Verify GET /api/health reports healthy and model_loaded."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "healthy"
    assert data["model_loaded"] is True
    assert data["supported_locations_count"] > 100


def test_get_locations(client):
    """Verify GET /api/locations returns valid locations array."""
    response = client.get("/api/locations")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert isinstance(data["locations"], list)
    assert len(data["locations"]) > 100
    assert "Whitefield" in data["locations"]


def test_predict_valid_payload(client):
    """Verify POST /api/predict succeeds with valid property details."""
    payload = {
        "location": "Whitefield",
        "total_sqft": 1650,
        "bhk": 3,
        "bath": 2,
    }
    response = client.post(
        "/api/predict",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert "prediction" in data
    pred = data["prediction"]
    assert pred["price_lakhs"] > 0
    assert pred["price_rupees"] > 0
    assert "formatted_lakhs" in pred
    assert "formatted_rupees" in pred
    assert "price_per_sqft" in pred
    assert "confidence_range" in pred
    assert "disclaimer" in data
    assert data["property_details"]["location"] == "Whitefield"


def test_predict_alternative_field_names(client):
    """Verify POST /api/predict accepts alternative keys (area, bedrooms, bathrooms)."""
    payload = {
        "location": "Electronic City",
        "area": 1200,
        "bedrooms": 2,
        "bathrooms": 2,
    }
    response = client.post(
        "/api/predict",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["prediction"]["price_lakhs"] > 0


def test_predict_missing_fields_validation(client):
    """Verify POST /api/predict rejects missing required fields with HTTP 400."""
    payload = {
        "location": "Whitefield",
        # missing total_sqft, bhk, bath
    }
    response = client.post(
        "/api/predict",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 400
    data = response.get_json()
    assert "validation_errors" in data
    assert "total_sqft" in data["validation_errors"]
    assert "bhk" in data["validation_errors"]
    assert "bath" in data["validation_errors"]


def test_predict_invalid_numeric_ranges(client):
    """Verify POST /api/predict validates area, bhk, and bath boundaries."""
    # Negative area
    response = client.post(
        "/api/predict",
        data=json.dumps({"location": "Whitefield", "total_sqft": -50, "bhk": 2, "bath": 2}),
        content_type="application/json",
    )
    assert response.status_code == 400
    data = response.get_json()
    assert "total_sqft" in data["validation_errors"]

    # Excessive BHK
    response = client.post(
        "/api/predict",
        data=json.dumps({"location": "Whitefield", "total_sqft": 1000, "bhk": 50, "bath": 2}),
        content_type="application/json",
    )
    assert response.status_code == 400
    assert "bhk" in response.get_json()["validation_errors"]


def test_predict_unsupported_location(client):
    """Verify POST /api/predict rejects unsupported location with helpful message."""
    payload = {
        "location": "NonExistentFantasyLand12345",
        "total_sqft": 1200,
        "bhk": 2,
        "bath": 2,
    }
    response = client.post(
        "/api/predict",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 400
    data = response.get_json()
    assert "location" in data["validation_errors"]


def test_predict_non_json_request(client):
    """Verify POST /api/predict rejects non-JSON requests with HTTP 400."""
    response = client.post("/api/predict", data="plain text data")
    assert response.status_code == 400


def test_get_metrics(client):
    """Verify GET /api/metrics returns genuine model metrics."""
    response = client.get("/api/metrics")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    metrics = data["metrics"]
    assert "model_name" in metrics
    assert "selected_metrics" in metrics
    assert metrics["selected_metrics"]["r2_score"] > 0.5


def test_get_insights(client):
    """Verify GET /api/insights returns market statistics for charts."""
    response = client.get("/api/insights")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    insights = data["insights"]
    assert "price_distribution" in insights
    assert "bhk_distribution" in insights
    assert "top_locations" in insights
    assert "area_vs_price" in insights


def test_history_flow_and_export(client):
    """Verify prediction history lifecycle: save, list, single item, export, clear."""
    # 1. Clear any prior test entries
    client.delete("/api/history")

    # 2. Make two predictions
    p1 = {"location": "Whitefield", "total_sqft": 1400, "bhk": 3, "bath": 2}
    p2 = {"location": "Indiranagar", "total_sqft": 2400, "bhk": 4, "bath": 3}
    r1 = client.post("/api/predict", data=json.dumps(p1), content_type="application/json")
    r2 = client.post("/api/predict", data=json.dumps(p2), content_type="application/json")
    assert r1.status_code == 200
    assert r2.status_code == 200

    id1 = r1.get_json()["history_id"]
    id2 = r2.get_json()["history_id"]

    # 3. List history
    hist_resp = client.get("/api/history")
    assert hist_resp.status_code == 200
    hist_data = hist_resp.get_json()
    assert hist_data["total"] >= 2
    assert len(hist_data["history"]) >= 2

    # 4. Filter history by search
    search_resp = client.get("/api/history?search=Indiranagar")
    assert search_resp.status_code == 200
    search_data = search_resp.get_json()
    assert any("Indira" in h["location"] for h in search_data["history"])

    # 5. Get single item
    item_resp = client.get(f"/api/history/{id1}")
    assert item_resp.status_code == 200
    assert item_resp.get_json()["record"]["id"] == id1

    # 6. Export CSV
    export_resp = client.get("/api/history/export")
    assert export_resp.status_code == 200
    assert "text/csv" in export_resp.content_type
    csv_text = export_resp.data.decode("utf-8")
    assert "Whitefield" in csv_text
    assert "Indira Nagar" in csv_text

    # 7. Delete single item
    del_resp = client.delete(f"/api/history/{id1}")
    assert del_resp.status_code == 200

    # Verify deleted
    item_resp_after = client.get(f"/api/history/{id1}")
    assert item_resp_after.status_code == 404

    # 8. Clear all history
    clear_resp = client.delete("/api/history")
    assert clear_resp.status_code == 200
    after_clear_resp = client.get("/api/history")
    assert after_clear_resp.get_json()["total"] == 0


def test_frontend_static_routes(client):
    """Verify frontend static files index.html, style.css, script.js are served."""
    index_resp = client.get("/")
    assert index_resp.status_code == 200
    assert b"HomeValue AI" in index_resp.data

    css_resp = client.get("/style.css")
    assert css_resp.status_code == 200
    assert b"--bg-primary" in css_resp.data

    js_resp = client.get("/script.js")
    assert js_resp.status_code == 200
    assert b"HomeValue AI" in js_resp.data


def test_user_preferences(client):
    """Verify GET and POST /api/preferences."""
    # Set theme preference
    post_resp = client.post(
        "/api/preferences",
        data=json.dumps({"key": "theme", "value": "dark"}),
        content_type="application/json",
    )
    assert post_resp.status_code == 200

    # Retrieve theme preference
    get_resp = client.get("/api/preferences?key=theme")
    assert get_resp.status_code == 200
    assert get_resp.get_json()["value"] == "dark"
