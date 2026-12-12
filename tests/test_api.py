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
    # Authenticate test client
    client.post("/api/auth/register", json={
        "full_name": "API Tester",
        "email": "api_test_flow@example.com",
        "password": "password123",
        "confirm_password": "password123",
    })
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


def test_history_filtering_sorting_and_locations(client):
    """Verify history filtering by location, sorting, and locations list endpoint."""
    # Authenticate test client
    client.post("/api/auth/register", json={
        "full_name": "Filter Tester",
        "email": "api_test_filter@example.com",
        "password": "password123",
        "confirm_password": "password123",
    })
    # Seed 2 predictions
    p1 = {"location": "Whitefield", "total_sqft": 1500, "bhk": 3, "bath": 2}
    p2 = {"location": "Electronic City", "total_sqft": 1000, "bhk": 2, "bath": 2}
    client.post("/api/predict", data=json.dumps(p1), content_type="application/json")
    client.post("/api/predict", data=json.dumps(p2), content_type="application/json")

    # Check /api/history/locations
    loc_resp = client.get("/api/history/locations")
    assert loc_resp.status_code == 200
    loc_data = loc_resp.get_json()
    assert loc_data["success"] is True
    assert "Whitefield" in loc_data["locations"]
    assert "Electronic City" in loc_data["locations"]

    # Filter by location
    filt_resp = client.get("/api/history?location=Whitefield")
    assert filt_resp.status_code == 200
    filt_data = filt_resp.get_json()
    assert all(r["location"] == "Whitefield" for r in filt_data["history"])

    # Sort by total_sqft descending
    sort_resp = client.get("/api/history?sort_by=total_sqft&sort_order=desc")
    assert sort_resp.status_code == 200
    records = sort_resp.get_json()["history"]
    if len(records) >= 2:
        assert records[0]["total_sqft"] >= records[1]["total_sqft"]

    # Pagination via ?page=2&limit=1
    p1_resp = client.get("/api/history?page=1&limit=1&sort_by=total_sqft&sort_order=desc")
    p2_resp = client.get("/api/history?page=2&limit=1&sort_by=total_sqft&sort_order=desc")
    assert p1_resp.status_code == 200 and p2_resp.status_code == 200
    p1_data, p2_data = p1_resp.get_json(), p2_resp.get_json()
    assert p1_data["page"] == 1 and p2_data["page"] == 2
    assert p1_data["history"][0]["id"] != p2_data["history"][0]["id"]


def test_map_config_endpoint(client):
    """Verify GET /api/map/config returns map providers, satellite metadata, and center."""
    resp = client.get("/api/map/config")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert "default_center" in data
    assert "lat" in data["default_center"]
    assert "satellite_provider" in data
    assert "Esri" in data["satellite_provider"]["name"]
    assert "road_provider" in data
    assert "supported_cities" in data
    assert "Bengaluru" in data["supported_cities"]


def test_map_properties_endpoint(client):
    """Verify GET /api/map/properties returns property markers with coordinates and filters."""
    # All properties
    resp = client.get("/api/map/properties?limit=20")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert len(data["properties"]) > 0
    first_prop = data["properties"][0]
    assert "lat" in first_prop
    assert "lng" in first_prop
    assert "price_lakhs" in first_prop
    assert "formatted_price" in first_prop
    assert "bhk" in first_prop

    # Filter by city = Mumbai
    mumbai_resp = client.get("/api/map/properties?city=Mumbai")
    assert mumbai_resp.status_code == 200
    m_data = mumbai_resp.get_json()
    assert len(m_data["properties"]) > 0
    assert all("Mumbai" in p["city"] for p in m_data["properties"])

    # Filter by BHK = 2
    bhk_resp = client.get("/api/map/properties?bhk=2&limit=10")
    assert bhk_resp.status_code == 200
    b_data = bhk_resp.get_json()
    assert all(p["bhk"] == 2 for p in b_data["properties"])


def test_map_search_endpoint(client):
    """Verify GET /api/map/search handles query validation and location lookup."""
    # Empty query should fail with 400
    empty_resp = client.get("/api/map/search?q=")
    assert empty_resp.status_code == 400

    # Short query should fail with 400
    short_resp = client.get("/api/map/search?q=a")
    assert short_resp.status_code == 400

    # Valid search query
    search_resp = client.get("/api/map/search?q=Whitefield")
    assert search_resp.status_code == 200
    s_data = search_resp.get_json()
    assert s_data["success"] is True
    assert len(s_data["results"]) > 0
    assert any("Whitefield" in r["locality"] for r in s_data["results"])


def test_map_reverse_endpoint(client):
    """Verify GET /api/map/reverse returns geocoded address and locality."""
    # Missing coordinates should return 400
    bad_resp = client.get("/api/map/reverse")
    assert bad_resp.status_code == 400

    # Invalid coordinates format
    nan_resp = client.get("/api/map/reverse?lat=abc&lng=def")
    assert nan_resp.status_code == 400

    # Coordinates out of range
    oob_resp = client.get("/api/map/reverse?lat=150.0&lng=200.0")
    assert oob_resp.status_code == 400

    # Valid coordinates in Whitefield, Bengaluru
    valid_resp = client.get("/api/map/reverse?lat=12.9698&lng=77.7500")
    assert valid_resp.status_code == 200
    v_data = valid_resp.get_json()
    assert v_data["success"] is True
    assert v_data["is_bengaluru"] is True
    assert "locality" in v_data


def test_map_nearby_endpoint(client):
    """Verify GET /api/map/nearby returns amenities with distance."""
    # Missing coordinates
    bad_resp = client.get("/api/map/nearby")
    assert bad_resp.status_code == 400

    # Valid request
    valid_resp = client.get("/api/map/nearby?lat=12.9698&lng=77.7500&radius=3000&category=all")
    assert valid_resp.status_code == 200
    n_data = valid_resp.get_json()
    assert n_data["success"] is True
    assert "places" in n_data
    assert isinstance(n_data["places"], list)


def test_predict_pan_india_metros(client):
    """Verify POST /api/predict works seamlessly for cities and localities across India."""
    test_cases = [
        {"location": "Bandra West, Mumbai", "total_sqft": 1100, "bhk": 2, "bath": 2, "expected_city": "Mumbai"},
        {"location": "Cyber City, Gurgaon", "total_sqft": 1850, "bhk": 3, "bath": 3, "expected_city": "Delhi NCR / Gurgaon"},
        {"location": "Banjara Hills, Hyderabad", "total_sqft": 2400, "bhk": 4, "bath": 4, "expected_city": "Hyderabad"},
        {"location": "Kothrud, Pune", "total_sqft": 1250, "bhk": 2, "bath": 2, "expected_city": "Pune"},
    ]

    for tc in test_cases:
        payload = {
            "location": tc["location"],
            "total_sqft": tc["total_sqft"],
            "bhk": tc["bhk"],
            "bath": tc["bath"],
        }
        resp = client.post("/api/predict", data=json.dumps(payload), content_type="application/json")
        assert resp.status_code == 200, f"Prediction failed for {tc['location']}: {resp.get_data(as_text=True)}"
        data = resp.get_json()
        assert data["success"] is True
        assert data["prediction"]["price_lakhs"] > 0
        assert data["prediction"]["price_per_sqft"] > 0
        assert "regional_metadata" in data
        assert data["regional_metadata"]["pricing_factor"] > 0


def test_predict_pin_code_524226(client):
    """Verify POST /api/predict recognizes 6-digit PIN code 524226 and resolves it accurately."""
    payload = {
        "location": "524226",
        "total_sqft": 1200,
        "bhk": 2,
        "bath": 2,
    }
    resp = client.post("/api/predict", data=json.dumps(payload), content_type="application/json")
    assert resp.status_code == 200, f"PIN 524226 prediction failed: {resp.get_data(as_text=True)}"
    data = resp.get_json()
    assert data["success"] is True
    assert data["prediction"]["price_lakhs"] > 0
    resolved_loc = data["property_details"]["location"]
    # Check that Andhra Pradesh or Nellore or 524226 was recognized
    assert any(term in resolved_loc for term in ["524226", "Andhra Pradesh", "Nellore", "Udayagiri"])
    assert "regional_metadata" in data
    assert data["regional_metadata"]["state"] == "Andhra Pradesh"


def test_predict_andhra_pradesh_and_villages(client):
    """Verify POST /api/predict works for districts and cities in Andhra Pradesh."""
    for loc_name in ["Nellore", "Vijayawada", "Visakhapatnam", "Andhra Pradesh"]:
        payload = {
            "location": loc_name,
            "total_sqft": 1400,
            "bhk": 3,
            "bath": 2,
        }
        resp = client.post("/api/predict", data=json.dumps(payload), content_type="application/json")
        assert resp.status_code == 200, f"Prediction failed for {loc_name}"
        data = resp.get_json()
        assert data["success"] is True
        assert data["prediction"]["price_lakhs"] > 0


def test_map_search_pin_code_524226(client):
    """Verify GET /api/map/search?q=524226 returns postal circle results with is_model_supported=True."""
    resp = client.get("/api/map/search?q=524226")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert len(data["results"]) > 0
    first = data["results"][0]
    assert first["is_model_supported"] is True
    assert any(term in first["display_name"] for term in ["524226", "Nellore", "Andhra Pradesh", "Udayagiri"])


def test_map_config_zero_key_mode(client):
    """Verify GET /api/map/config exposes zero_key_mode and satellite imagery config."""
    resp = client.get("/api/map/config")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["zero_key_mode"] is True
    assert "satellite_provider" in data
    assert "Esri" in data["satellite_provider"]["name"]


def test_map_properties_pan_india_balanced(client):
    """Verify GET /api/map/properties?city=all returns properties across Indian regions."""
    resp = client.get("/api/map/properties?city=all&limit=100")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    props = data["properties"]
    assert len(props) > 0
    cities = {p["city"] for p in props}
    # Verify non-Bengaluru pan-India regions are represented
    assert "Andhra Pradesh" in cities or any("Nellore" in p["locality"] for p in props)


def test_settlement_pricing_hierarchy(client):
    """Verify city produces high price, district medium price, and village low price."""
    base_prop = {
        "location": "Nellore",
        "total_sqft": 1200,
        "bhk": 2,
        "bath": 2,
    }

    # City (High)
    resp_city = client.post("/api/predict", json={**base_prop, "settlement_type": "city"})
    assert resp_city.status_code == 200
    data_city = resp_city.get_json()
    price_city = data_city["prediction"]["price_lakhs"]
    assert data_city["settlement_analysis"]["pricing_level"] == "city"
    assert data_city["settlement_analysis"]["tier_label"] == "High"

    # District (Medium)
    resp_dist = client.post("/api/predict", json={**base_prop, "settlement_type": "district"})
    assert resp_dist.status_code == 200
    data_dist = resp_dist.get_json()
    price_dist = data_dist["prediction"]["price_lakhs"]
    assert data_dist["settlement_analysis"]["pricing_level"] == "district"
    assert data_dist["settlement_analysis"]["tier_label"] == "Medium"

    # Village (Low)
    resp_vil = client.post("/api/predict", json={**base_prop, "settlement_type": "village"})
    assert resp_vil.status_code == 200
    data_vil = resp_vil.get_json()
    price_vil = data_vil["prediction"]["price_lakhs"]
    assert data_vil["settlement_analysis"]["pricing_level"] == "village"
    assert data_vil["settlement_analysis"]["tier_label"] == "Low"

    # Strict hierarchy verification: City > District > Village
    assert price_city > price_dist, f"Expected City price {price_city} > District price {price_dist}"
    assert price_dist > price_vil, f"Expected District price {price_dist} > Village price {price_vil}"

    # Verify comparison payload contains all 3 tiers
    comp = data_city["settlement_analysis"]["comparison"]
    assert "city" in comp and "district" in comp and "village" in comp
    assert comp["city"]["price_lakhs"] > comp["district"]["price_lakhs"] > comp["village"]["price_lakhs"]


def test_settlement_auto_detect_rural_pin(client):
    """Verify PIN code 524226 auto-detects village tier with low pricing."""
    payload = {
        "location": "524226",
        "total_sqft": 1200,
        "bhk": 2,
        "bath": 2,
        "settlement_type": "auto",
    }
    resp = client.post("/api/predict", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["settlement_analysis"]["pricing_level"] == "village"
    assert data["settlement_analysis"]["tier_label"] == "Low"
    assert data["prediction"]["price_lakhs"] < 40.0


def test_settlement_query_override(client):
    """Verify explicit settlement wording in location query correctly assigns tier."""
    base = {"total_sqft": 1200, "bhk": 2, "bath": 2}

    resp_c = client.post("/api/predict", json={**base, "location": "Nellore City"})
    assert resp_c.status_code == 200
    assert resp_c.get_json()["settlement_analysis"]["pricing_level"] == "city"

    resp_d = client.post("/api/predict", json={**base, "location": "Nellore District"})
    assert resp_d.status_code == 200
    assert resp_d.get_json()["settlement_analysis"]["pricing_level"] == "district"

    resp_v = client.post("/api/predict", json={**base, "location": "Nellore Village"})
    assert resp_v.status_code == 200
    assert resp_v.get_json()["settlement_analysis"]["pricing_level"] == "village"


def test_map_config_provider_guidance(client):
    """Verify GET /api/map/config returns configuration status, providers, and setup guidance."""
    resp = client.get("/api/map/config")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert "google_maps_configured" in data
    assert isinstance(data["google_maps_configured"], bool)
    assert data["env_var_name"] == "GOOGLE_MAPS_API_KEY"
    assert data["vite_var_name"] == "VITE_GOOGLE_MAPS_API_KEY"
    assert "active_provider" in data
    assert "satellite_provider" in data
    assert "instructions" in data
    assert "steps" in data["instructions"]


def test_land_site_prediction_mode(client):
    """Verify POST /api/predict in Land/Site mode succeeds without BHK/Bath and returns land metrics."""
    payload = {
        "location": "Whitefield",
        "total_sqft": 2400,
        "property_mode": "land",
        # Notice bhk and bath omitted
    }
    resp = client.post("/api/predict", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert data["property_details"]["property_mode"] == "land"
    assert "land_metrics" in data["prediction"]

    metrics = data["prediction"]["land_metrics"]
    assert metrics["area_sqft"] == 2400
    assert metrics["rate_per_sqft"] > 0
    assert metrics["rate_per_sqyard"] > 0
    assert metrics["rate_per_cent"] > 0
    assert metrics["rate_per_guntha"] > 0
    assert metrics["rate_per_acre"] > 0
    # 1 sq yard = 9 sq ft, so rate per sq yard should be ~9x rate per sq ft
    assert round(metrics["rate_per_sqyard"] / metrics["rate_per_sqft"]) == 9


def test_predict_nellore_andhra_pradesh_coordinates_and_model_schema(client):
    """
    Verify entering 'Nellore, Andhra Pradesh':
    1. Identifies address and coordinates (latitude, longitude, resolved locality).
    2. Uses existing price-prediction model with its trained feature schema ('location', 'total_sqft', 'bath', 'bhk').
    3. Displays predicted price (total property value in Lakhs & INR, and price per sq ft).
    """
    payload = {
        "location": "Nellore, Andhra Pradesh",
        "total_sqft": 1200,
        "bhk": 2,
        "bath": 2,
    }
    resp = client.post("/api/predict", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True

    # 1. Address and coordinates identification
    assert "coordinates" in data
    coords = data["coordinates"]
    assert coords["latitude"] is not None
    assert coords["longitude"] is not None
    assert round(coords["latitude"], 2) == 14.44
    assert round(coords["longitude"], 2) == 79.99
    assert coords["resolved_locality"] == "Nellore Urban"
    assert "Nellore" in coords["resolved_address"]
    assert "Andhra Pradesh" in coords["resolved_address"]

    # 2. Existing price-prediction model & feature schema
    assert "model_metadata" in data
    model_meta = data["model_metadata"]
    assert "feature_schema" in model_meta
    assert model_meta["feature_schema"] == ["location", "total_sqft", "bath", "bhk"]
    assert "pipeline_input" in model_meta
    assert model_meta["pipeline_input"]["location"] == "Other"
    assert model_meta["pipeline_input"]["total_sqft"] == 1200.0
    assert model_meta["pipeline_input"]["bhk"] == 2
    assert model_meta["pipeline_input"]["bath"] == 2

    # 3. Predicted price: total property value and price per sq ft
    pred = data["prediction"]
    assert pred["price_lakhs"] > 0
    assert pred["price_rupees"] > 0
    assert "formatted_lakhs" in pred
    assert "formatted_rupees" in pred
    assert pred["price_per_sqft"] > 0
    assert "formatted_price_per_sqft" in pred
    # Math consistency
    assert pred["price_rupees"] == int(round(pred["price_lakhs"] * 100000.0))
    assert round(pred["price_per_sqft"], 1) == round(pred["price_rupees"] / 1200.0, 1)


def test_predict_compare_valid(client):
    """Verify POST /api/predict/compare compares multiple locations accurately."""
    payload = {
        "locations": ["Whitefield", "Nellore, Andhra Pradesh", "524226"],
        "total_sqft": 1500,
        "bhk": 3,
        "bath": 2,
    }
    resp = client.post(
        "/api/predict/compare",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert data["count"] == 3
    assert len(data["comparisons"]) == 3
    
    comp0 = data["comparisons"][0]
    assert comp0["is_base"] is True
    assert comp0["difference_lakhs"] == 0.0
    assert comp0["price_lakhs"] > 0
    assert "formatted_lakhs" in comp0
    assert "formatted_price_per_sqft" in comp0

    comp1 = data["comparisons"][1]
    assert comp1["is_base"] is False
    assert comp1["price_lakhs"] > 0

    comp2 = data["comparisons"][2]
    assert comp2["is_base"] is False
    assert comp2["price_lakhs"] > 0


def test_predict_compare_invalid_locations(client):
    """Verify POST /api/predict/compare validates locations list."""
    # Fewer than 2 locations
    resp = client.post(
        "/api/predict/compare",
        data=json.dumps({"locations": ["Whitefield"], "total_sqft": 1200, "bhk": 2, "bath": 2}),
        content_type="application/json",
    )
    assert resp.status_code == 400
    assert resp.get_json()["success"] is False

    # Non-list locations
    resp2 = client.post(
        "/api/predict/compare",
        data=json.dumps({"locations": "Whitefield", "total_sqft": 1200, "bhk": 2, "bath": 2}),
        content_type="application/json",
    )
    assert resp2.status_code == 400
    assert resp2.get_json()["success"] is False







def test_same_location_different_string_consistency(client):
    """Verify same-location/different-string produces identical price and resolution."""
    variants = [
        "Whitefield",
        "Whitefield, Bengaluru",
        "Whitefield, Bangalore",
        "Whitefield 560066",
        "Whitefield, Bangalore, Karnataka",
    ]
    prices = []
    for var in variants:
        payload = {"location": var, "total_sqft": 1500, "bhk": 3, "bath": 2}
        resp = client.post("/api/predict", json=payload)
        assert resp.status_code == 200, f"Failed for {var}"
        data = resp.get_json()
        assert data["success"] is True
        prices.append(data["prediction"]["price_lakhs"])
        assert data["property_details"]["resolved_locality"] == "Whitefield"

    # All prices must be exactly identical
    assert len(set(prices)) == 1, f"Price discrepancy across identical locations: {prices}"
    assert prices[0] == 75.84


def test_predict_pdf_endpoint(client):
    """Verify POST /api/predict/pdf returns downloadable PDF valuation report."""
    payload = {
        "location": "Whitefield, Bengaluru",
        "total_sqft": 1650,
        "bhk": 3,
        "bath": 2,
    }
    resp = client.post("/api/predict/pdf", json=payload)
    assert resp.status_code == 200
    assert resp.headers["Content-Type"] == "application/pdf"
    assert "attachment; filename=" in resp.headers["Content-Disposition"]
    assert len(resp.data) > 5000
    assert resp.data[:4] == b"%PDF"


def test_history_item_pdf_endpoint(client):
    """Verify GET /api/history/<id>/pdf downloads official PDF certificate."""
    # Authenticate test client
    client.post("/api/auth/register", json={
        "full_name": "PDF Tester",
        "email": "api_test_pdf@example.com",
        "password": "password123",
        "confirm_password": "password123",
    })
    # Create prediction
    p = {"location": "Whitefield", "total_sqft": 1500, "bhk": 3, "bath": 2}
    r = client.post("/api/predict", json=p)
    assert r.status_code == 200

    # Get latest history item
    h_resp = client.get("/api/history?limit=1")
    assert h_resp.status_code == 200
    records = h_resp.get_json()["history"]
    assert len(records) > 0
    rec_id = records[0]["id"]

    # Download PDF
    pdf_resp = client.get(f"/api/history/{rec_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["Content-Type"] == "application/pdf"
    assert pdf_resp.data[:4] == b"%PDF"
    assert len(pdf_resp.data) > 5000


def test_data_availability_and_limitations(client):
    """Verify response includes data_availability and transparent_limitations."""
    payload = {"location": "Whitefield", "total_sqft": 1500, "bhk": 3, "bath": 2}
    resp = client.post("/api/predict", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()
    assert "data_availability" in data
    assert "transparent_limitations" in data
    assert data["data_availability"]["evidence_tier"] == "Tier-1 Direct Registry Match"
    assert data["data_availability"]["confidence_score"] == 94
    assert "error_band_rmse" in data["transparent_limitations"]
    assert len(data["transparent_limitations"]["unmodeled_factors"]) >= 3
