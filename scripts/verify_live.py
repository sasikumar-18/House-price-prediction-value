import io
import os
import sys
import requests

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from database import get_db_connection

if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://127.0.0.1:5000"


def verify_live():
    print("Testing live endpoints...")
    # 1. Test frontend
    res = requests.get(f"{BASE_URL}/")
    assert res.status_code == 200
    html = res.text
    assert 'data-theme="light"' in html, "Default theme should be light"
    assert 'downloadPdfBtn' in html, "downloadPdfBtn should be in index.html"
    assert 'localityExplorerSelect' in html, "localityExplorerSelect should be in index.html"
    print("[PASS] Frontend HTML loaded with light theme and new components")

    # 2. Test predict API (guest)
    pred_res = requests.post(
        f"{BASE_URL}/api/predict",
        json={'location': 'Whitefield, Bengaluru', 'total_sqft': 1500, 'bhk': 3, 'bath': 2},
    )
    assert pred_res.status_code == 200
    pred = pred_res.json()
    assert pred['success'] is True
    assert 'data_availability' in pred, "Missing data_availability"
    assert 'transparent_limitations' in pred, "Missing transparent_limitations"
    print(f"[PASS] Prediction API returns Grade: {pred['data_availability']['valuation_grade']}")

    # 3. Test PDF generation API
    pdf_res = requests.post(f"{BASE_URL}/api/predict/pdf", json=pred)
    assert pdf_res.status_code == 200
    pdf_data = pdf_res.content
    assert pdf_data.startswith(b'%PDF'), "PDF data should begin with %PDF header"
    print(f"[PASS] PDF Prediction API returned valid PDF byte stream ({len(pdf_data)} bytes)")

    # 4. Test Authenticated History & History PDF API (with cleanup)
    session = requests.Session()
    test_email = "verify_live_temp@example.com"
    with get_db_connection() as conn:
        conn.execute("DELETE FROM prediction_history WHERE user_id IN (SELECT id FROM users WHERE email = ?)", (test_email,))
        conn.execute("DELETE FROM users WHERE email = ?", (test_email,))

    reg_res = session.post(f"{BASE_URL}/api/auth/register", json={
        "full_name": "Verify Live User",
        "email": test_email,
        "password": "Password123!",
        "confirm_password": "Password123!",
    })
    assert reg_res.status_code == 201

    auth_pred = session.post(
        f"{BASE_URL}/api/predict",
        json={'location': 'Whitefield, Bengaluru', 'total_sqft': 1500, 'bhk': 3, 'bath': 2},
    )
    assert auth_pred.status_code == 200

    res_hist = session.get(f"{BASE_URL}/api/history?limit=1")
    assert res_hist.status_code == 200
    hist = res_hist.json()
    assert hist['history'], "Expected authenticated user history item"
    record_id = hist['history'][0]['id']

    res_hpdf = session.get(f"{BASE_URL}/api/history/{record_id}/pdf")
    assert res_hpdf.status_code == 200
    hpdf_data = res_hpdf.content
    assert hpdf_data.startswith(b'%PDF'), "History PDF should begin with %PDF header"
    print(f"[PASS] History PDF endpoint returned valid PDF ({len(hpdf_data)} bytes) for record #{record_id}")

    with get_db_connection() as conn:
        conn.execute("DELETE FROM prediction_history WHERE user_id IN (SELECT id FROM users WHERE email = ?)", (test_email,))
        conn.execute("DELETE FROM users WHERE email = ?", (test_email,))

    # 5. Test Insights API
    res_ins = requests.get(f"{BASE_URL}/api/insights")
    assert res_ins.status_code == 200
    ins = res_ins.json()
    assert 'locality_benchmarks' in ins['insights'], "Missing locality_benchmarks"
    assert 'metro_comparisons' in ins['insights'], "Missing metro_comparisons"
    print(f"[PASS] Insights API returned {len(ins['insights']['locality_benchmarks'])} locality benchmarks and {len(ins['insights']['metro_comparisons'])} metro comparisons")
    print("ALL LIVE ENDPOINT CHECKS PASSED 100%!")


if __name__ == '__main__':
    verify_live()
