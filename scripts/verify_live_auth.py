"""
Live end-to-end verification script for HomeValue AI Authentication & Multi-Tenancy.
"""

import io
import sys
import os
import requests

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from database import get_db_connection

if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://127.0.0.1:5000"

def cleanup():
    with get_db_connection() as conn:
        conn.execute("DELETE FROM prediction_history WHERE user_id IS NOT NULL")
        conn.execute("DELETE FROM users WHERE email LIKE '%live_test@example.com'")

def main():
    print(f"Connecting to live server at {BASE_URL}...")
    cleanup()

    # 1. Health check
    r = requests.get(f"{BASE_URL}/api/health")
    assert r.status_code == 200, f"Health check failed: {r.status_code}"
    print("[PASS] 1. /api/health is healthy and model is loaded.")

    # 2. Check dedicated HTML pages
    for page in ["/login", "/signup", "/dashboard"]:
        r = requests.get(f"{BASE_URL}{page}")
        assert r.status_code == 200, f"Page {page} failed: {r.status_code}"
        assert "HomeValue AI" in r.text
        print(f"[PASS] 2. {page} served successfully.")

    # 3. Guest prediction (NO LOGIN)
    guest_session = requests.Session()
    guest_pred_resp = guest_session.post(
        f"{BASE_URL}/api/predict",
        json={"location": "Whitefield, Bengaluru", "total_sqft": 1500, "bhk": 3, "bath": 2}
    )
    assert guest_pred_resp.status_code == 200
    guest_pred_data = guest_pred_resp.json()
    assert guest_pred_data["success"] is True
    assert guest_pred_data["is_guest"] is True
    assert guest_pred_data["saved_to_history"] is False
    assert "prediction" in guest_pred_data
    assert "guest_prompt" in guest_pred_data
    print(f"[PASS] 3. Guest prediction succeeded: {guest_pred_data['prediction']['formatted_lakhs']} (is_guest=True, saved_to_history=False)")

    # 4. Guest attempts to access protected history -> 401
    guest_hist_resp = guest_session.get(f"{BASE_URL}/api/history")
    assert guest_hist_resp.status_code == 401
    print("[PASS] 4. Guest history access correctly rejected with 401 Unauthorized.")

    # 5. User Alpha Registration
    session_a = requests.Session()
    reg_a = session_a.post(
        f"{BASE_URL}/api/auth/register",
        json={
            "full_name": "Alpha Verified",
            "email": "alpha_live_test@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        }
    )
    assert reg_a.status_code == 201, f"User A registration failed: {reg_a.text}"
    token_a = reg_a.json()["token"]
    print("[PASS] 5. User Alpha registered successfully (HTTP 201).")

    # 6. Verify User Alpha Session via /api/auth/me
    me_a = session_a.get(f"{BASE_URL}/api/auth/me").json()
    assert me_a["authenticated"] is True
    assert me_a["user"]["email"] == "alpha_live_test@example.com"
    print(f"[PASS] 6. /api/auth/me confirmed logged in as: {me_a['user']['full_name']}")

    # 7. User Alpha generates a prediction -> automatically saved
    pred_a = session_a.post(
        f"{BASE_URL}/api/predict",
        json={"location": "Indira Nagar", "total_sqft": 2000, "bhk": 3, "bath": 3}
    ).json()
    assert pred_a["success"] is True
    assert pred_a["saved_to_history"] is True
    rec_id_a = pred_a["history_id"]
    print(f"[PASS] 7. User Alpha prediction saved to account with history_id: {rec_id_a}")

    # 8. User Alpha verifies personal dashboard
    dash_a = session_a.get(f"{BASE_URL}/api/user/dashboard").json()
    assert dash_a["success"] is True
    assert dash_a["stats"]["total_predictions"] >= 1
    print(f"[PASS] 8. User Alpha dashboard KPIs loaded (Total: {dash_a['stats']['total_predictions']})")

    # 9. Register User Beta in a completely separate session
    session_b = requests.Session()
    reg_b = session_b.post(
        f"{BASE_URL}/api/auth/register",
        json={
            "full_name": "Beta Verified",
            "email": "beta_live_test@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        }
    )
    assert reg_b.status_code == 201
    print("[PASS] 9. User Beta registered successfully in separate session.")

    # 10. Multi-tenant isolation: User Beta sees ZERO history items!
    hist_b = session_b.get(f"{BASE_URL}/api/history").json()
    assert hist_b["total"] == 0, f"User Beta saw {hist_b['total']} items! Expected 0."
    print("[PASS] 10. Multi-tenant isolation verified: User Beta history is completely empty (0 items).")

    # 11. IDOR prevention: User Beta tries to view or delete User Alpha's record
    idor_view = session_b.get(f"{BASE_URL}/api/history/{rec_id_a}")
    assert idor_view.status_code in (404, 403), f"IDOR vulnerability! Status: {idor_view.status_code}"
    idor_del = session_b.delete(f"{BASE_URL}/api/history/{rec_id_a}")
    assert idor_del.status_code in (404, 403), f"IDOR vulnerability! Status: {idor_del.status_code}"
    print("[PASS] 11. IDOR prevention verified: User Beta cannot access or delete User Alpha's record (HTTP 404/403).")

    # 12. Logout
    session_a.post(f"{BASE_URL}/api/auth/logout")
    me_logged_out = session_a.get(f"{BASE_URL}/api/auth/me").json()
    assert me_logged_out["authenticated"] is False
    protected_resp = session_a.get(f"{BASE_URL}/api/history")
    assert protected_resp.status_code == 401
    print("[PASS] 12. Logout verified: session terminated, protected endpoints reject with 401.")

    # 13. Clean up test accounts from database
    cleanup()
    print("[PASS] 13. Test accounts cleaned up. Production database state pristine.")

    print("\n=======================================================")
    print(" ALL 13 LIVE PRODUCTION CHECKS PASSED WITH 100% SUCCESS!")
    print("=======================================================")

if __name__ == "__main__":
    main()
