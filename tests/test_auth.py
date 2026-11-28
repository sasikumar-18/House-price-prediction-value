"""
Authentication & Multi-Tenant Prediction History Test Suite for HomeValue AI.
Tests the 10 core requirements:
1. Guest can generate property valuation without login.
2. Guest predictions are not added to personal prediction history.
3. User A can register, log in, and save predictions.
4. User A can see only their own predictions.
5. User B can register and see only their own predictions.
6. User B cannot access User A's prediction history by changing an API ID (IDOR prevention).
7. User cannot delete another user's prediction.
8. Logged-in users can log out successfully.
9. After logout, protected APIs reject unauthenticated requests with 401 Unauthorized.
10. Existing prediction, market insights, charts, and ML functionality continue working.
"""

import json
import pytest
from app import create_app
from database import init_db, clear_all_history


@pytest.fixture
def app():
    """Create test application instance with testing configuration."""
    application = create_app()
    application.config.update({
        "TESTING": True,
        "SECRET_KEY": "test-auth-secret-key-928374",
    })
    with application.app_context():
        init_db()
    yield application


@pytest.fixture
def client(app):
    """Test client fixture."""
    return app.test_client()


def test_scenario_1_guest_can_predict_without_login(client):
    """1. Guest can generate a property valuation without login."""
    payload = {
        "location": "Whitefield, Bengaluru",
        "total_sqft": 1500,
        "bhk": 3,
        "bath": 2,
    }
    resp = client.post("/api/predict", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert "prediction" in data
    assert data["prediction"]["price_lakhs"] > 0
    assert data["is_guest"] is True
    assert data["saved_to_history"] is False
    assert "guest_prompt" in data
    assert data["history_id"] is None


def test_scenario_2_guest_predictions_not_in_personal_history(client):
    """2. Guest predictions are not added to personal prediction history and guest history access is protected."""
    # Make a guest prediction
    payload = {"location": "Sarjapur Road", "total_sqft": 1600, "bhk": 3, "bath": 2}
    pred_resp = client.post("/api/predict", json=payload)
    assert pred_resp.status_code == 200

    # Unauthenticated guest attempt to access personal history must be rejected with 401
    hist_resp = client.get("/api/history")
    assert hist_resp.status_code == 401
    hist_data = hist_resp.get_json()
    assert hist_data["success"] is False
    assert hist_data["code"] == "UNAUTHENTICATED"


def test_scenario_3_user_a_register_login_and_save_predictions(client):
    """3. User A can register, log in, and save predictions automatically."""
    # Register User A
    reg_payload = {
        "full_name": "Alice Sharma",
        "email": "alice@example.com",
        "password": "password123",
        "confirm_password": "password123",
    }
    reg_resp = client.post("/api/auth/register", json=reg_payload)
    assert reg_resp.status_code == 201
    reg_data = reg_resp.get_json()
    assert reg_data["success"] is True
    assert reg_data["user"]["email"] == "alice@example.com"
    user_a_id = reg_data["user"]["id"]

    # Verify session active via /api/auth/me
    me_resp = client.get("/api/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.get_json()["authenticated"] is True
    assert me_resp.get_json()["user"]["id"] == user_a_id

    # Generate prediction as User A
    pred_payload = {"location": "Whitefield", "total_sqft": 1500, "bhk": 3, "bath": 2}
    p_resp = client.post("/api/predict", json=pred_payload)
    assert p_resp.status_code == 200
    p_data = p_resp.get_json()
    assert p_data["saved_to_history"] is True
    assert p_data["is_guest"] is False
    assert p_data["user_id"] == user_a_id
    assert p_data["history_id"] is not None


def test_scenarios_4_and_5_user_isolation(client):
    """
    4. User A can see only their own predictions.
    5. User B can register and see only their own predictions.
    """
    # 1. Register and log in User A
    client.post("/api/auth/register", json={
        "full_name": "User Alpha",
        "email": "alpha@example.com",
        "password": "Password123!",
        "confirm_password": "Password123!",
    })
    # Save 2 predictions for User A
    p_a1 = client.post("/api/predict", json={"location": "Indira Nagar", "total_sqft": 2000, "bhk": 3, "bath": 3})
    p_a2 = client.post("/api/predict", json={"location": "Koramangala", "total_sqft": 1800, "bhk": 3, "bath": 2})
    assert p_a1.status_code == 200
    assert p_a2.status_code == 200
    id_a1 = p_a1.get_json()["history_id"]

    # User A checks history
    hist_a = client.get("/api/history").get_json()
    assert hist_a["total"] >= 2
    user_a_locs = [h["location"] for h in hist_a["history"]]
    assert "Indira Nagar" in user_a_locs
    assert "Koramangala" in user_a_locs

    # 2. Register User B in a new session
    client.post("/api/auth/logout")
    b_reg = client.post("/api/auth/register", json={
        "full_name": "User Beta",
        "email": "beta@example.com",
        "password": "Password123!",
        "confirm_password": "Password123!",
    })
    assert b_reg.status_code == 201

    # User B checks history immediately -> must be completely empty!
    hist_b_initial = client.get("/api/history").get_json()
    assert hist_b_initial["total"] == 0
    assert len(hist_b_initial["history"]) == 0

    # User B saves a prediction for Bandra West
    p_b1 = client.post("/api/predict", json={"location": "Bandra West", "total_sqft": 1100, "bhk": 2, "bath": 2})
    assert p_b1.status_code == 200

    # User B history must contain ONLY Bandra West, NOT User A's Indira Nagar or Koramangala!
    hist_b = client.get("/api/history").get_json()
    assert hist_b["total"] == 1
    assert "Bandra West" in hist_b["history"][0]["location"]
    for r in hist_b["history"]:
        assert r["location"] != "Indira Nagar"
        assert r["location"] != "Koramangala"


def test_scenario_6_idor_protection_cannot_view_other_user_record(client):
    """6. User B cannot access User A's prediction history by changing an API ID."""
    # Register User A and create a record
    client.post("/api/auth/register", json={
        "full_name": "User A",
        "email": "usera_idor@example.com",
        "password": "password123",
        "confirm_password": "password123",
    })
    resp_a = client.post("/api/predict", json={"location": "Indira Nagar", "total_sqft": 1800, "bhk": 3, "bath": 2})
    record_a_id = resp_a.get_json()["history_id"]

    # Verify User A can view own record
    a_view = client.get(f"/api/history/{record_a_id}")
    assert a_view.status_code == 200
    assert a_view.get_json()["record"]["id"] == record_a_id

    # Switch to User B
    client.post("/api/auth/logout")
    client.post("/api/auth/register", json={
        "full_name": "User B",
        "email": "userb_idor@example.com",
        "password": "password123",
        "confirm_password": "password123",
    })

    # User B attempts to access User A's record ID -> Must be 404 Not Found (or 403 Forbidden)
    b_view = client.get(f"/api/history/{record_a_id}")
    assert b_view.status_code in (404, 403)

    # User B attempts to download User A's certificate PDF -> Must be 404/403
    b_pdf = client.get(f"/api/history/{record_a_id}/pdf")
    assert b_pdf.status_code in (404, 403)


def test_scenario_7_cannot_delete_another_user_record(client):
    """7. User cannot delete another user's prediction."""
    # Register User A and create record
    client.post("/api/auth/register", json={
        "full_name": "Victim User",
        "email": "victim@example.com",
        "password": "password123",
        "confirm_password": "password123",
    })
    resp_a = client.post("/api/predict", json={"location": "Electronic City", "total_sqft": 1200, "bhk": 2, "bath": 2})
    record_a_id = resp_a.get_json()["history_id"]

    # Switch to Attacker User B
    client.post("/api/auth/logout")
    client.post("/api/auth/register", json={
        "full_name": "Attacker User",
        "email": "attacker@example.com",
        "password": "password123",
        "confirm_password": "password123",
    })

    # User B tries to delete User A's record
    del_attempt = client.delete(f"/api/history/{record_a_id}")
    assert del_attempt.status_code in (404, 403)

    # Log back in as User A and verify record is still intact
    client.post("/api/auth/logout")
    client.post("/api/auth/login", json={"email": "victim@example.com", "password": "password123"})
    verify_resp = client.get(f"/api/history/{record_a_id}")
    assert verify_resp.status_code == 200
    assert verify_resp.get_json()["record"]["id"] == record_a_id


def test_scenario_8_logout_successfully(client):
    """8. Logged-in users can log out successfully."""
    client.post("/api/auth/register", json={
        "full_name": "Logout Tester",
        "email": "logout_test@example.com",
        "password": "password123",
        "confirm_password": "password123",
    })
    me1 = client.get("/api/auth/me").get_json()
    assert me1["authenticated"] is True

    # Call logout
    logout_resp = client.post("/api/auth/logout")
    assert logout_resp.status_code == 200
    assert logout_resp.get_json()["success"] is True

    # Verify session is dead
    me2 = client.get("/api/auth/me").get_json()
    assert me2["authenticated"] is False
    assert me2["user"] is None


def test_scenario_9_after_logout_protected_apis_reject_unauthenticated_requests(client):
    """9. After logout, protected APIs reject unauthenticated requests with 401 Unauthorized."""
    # Register and create prediction
    client.post("/api/auth/register", json={
        "full_name": "Session Tester",
        "email": "session_test@example.com",
        "password": "password123",
        "confirm_password": "password123",
    })
    p_resp = client.post("/api/predict", json={"location": "Whitefield", "total_sqft": 1500, "bhk": 3, "bath": 2})
    rec_id = p_resp.get_json()["history_id"]

    # Logout
    client.post("/api/auth/logout")

    # Protected endpoints must all return 401
    assert client.get("/api/history").status_code == 401
    assert client.get(f"/api/history/{rec_id}").status_code == 401
    assert client.delete(f"/api/history/{rec_id}").status_code == 401
    assert client.delete("/api/history").status_code == 401
    assert client.get("/api/history/export").status_code == 401
    assert client.get(f"/api/history/{rec_id}/pdf").status_code == 401
    assert client.get("/api/user/dashboard").status_code == 401


def test_scenario_10_existing_public_features_continue_working(client):
    """10. Existing prediction, market insights, charts, and ML functionality continue working without login."""
    # Health check
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.get_json()["status"] == "healthy"

    # Locations
    locs = client.get("/api/locations")
    assert locs.status_code == 200
    assert len(locs.get_json()["locations"]) > 50

    # Market insights
    ins = client.get("/api/insights")
    assert ins.status_code == 200
    assert "price_distribution" in ins.get_json()["insights"]

    # Metrics
    m = client.get("/api/metrics")
    assert m.status_code == 200
    assert m.get_json()["metrics"]["selected_metrics"]["r2_score"] > 0.5

    # Map config
    mc = client.get("/api/map/config")
    assert mc.status_code == 200

    # Public prediction PDF
    pdf_resp = client.post("/api/predict/pdf", json={
        "location": "Whitefield, Bengaluru",
        "total_sqft": 1500,
        "bhk": 3,
        "bath": 2,
    })
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["Content-Type"] == "application/pdf"
    assert pdf_resp.data[:4] == b"%PDF"


def test_user_dashboard_analytics(client):
    """Verify GET /api/user/dashboard returns accurate personalized portfolio analytics."""
    client.post("/api/auth/register", json={
        "full_name": "Portfolio User",
        "email": "portfolio@example.com",
        "password": "password123",
        "confirm_password": "password123",
    })

    # Save 2 predictions
    client.post("/api/predict", json={"location": "Whitefield", "total_sqft": 1500, "bhk": 3, "bath": 2})
    client.post("/api/predict", json={"location": "Indira Nagar", "total_sqft": 2200, "bhk": 4, "bath": 3})

    dash_resp = client.get("/api/user/dashboard")
    assert dash_resp.status_code == 200
    dash_data = dash_resp.get_json()
    assert dash_data["success"] is True
    assert dash_data["user"]["full_name"] == "Portfolio User"
    stats = dash_data["stats"]
    assert stats["total_predictions"] == 2
    assert stats["max_price_lakhs"] > 50.0
    assert len(stats["recent_predictions"]) == 2
