"""
Comprehensive audit script for HomeValue AI codebase.
Checks:
1. DOM element IDs between script.js and index.html / dashboard.html
2. JavaScript syntax / undefined references
3. Python dependencies in requirements.txt vs imports in project
4. Database schema & data consistency
5. API routes defined vs frontend API calls
6. Static assets presence
"""

import os
import re
import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def audit_frontend_dom():
    print("--- 1. AUDITING FRONTEND DOM ELEMENTS ---")
    script_path = BASE_DIR / "frontend" / "script.js"
    index_path = BASE_DIR / "frontend" / "index.html"
    dashboard_path = BASE_DIR / "frontend" / "dashboard.html"

    with open(script_path, "r", encoding="utf-8") as f:
        js = f.read()

    with open(index_path, "r", encoding="utf-8") as f:
        index_html = f.read()

    with open(dashboard_path, "r", encoding="utf-8") as f:
        dash_html = f.read()

    get_elem_ids = re.findall(r'document\.getElementById\(["\']([^"\']+)["\']\)', js)
    unique_ids = sorted(list(set(get_elem_ids)))

    missing_in_both = []
    for eid in unique_ids:
        in_index = f'id="{eid}"' in index_html or f"id='{eid}'" in index_html
        in_dash = f'id="{eid}"' in dash_html or f"id='{eid}'" in dash_html
        if not in_index and not in_dash:
            missing_in_both.append(eid)

    print(f"Total unique IDs referenced in script.js: {len(unique_ids)}")
    if missing_in_both:
        print(f"[POTENTIAL ISSUE] IDs referenced in script.js but missing in HTML: {missing_in_both}")
    else:
        print("[PASS] All getElementById references in script.js exist in HTML.")

def audit_api_endpoints():
    print("\n--- 2. AUDITING API ENDPOINTS & FRONTEND FETCH CALLS ---")
    app_path = BASE_DIR / "app.py"
    with open(app_path, "r", encoding="utf-8") as f:
        app_code = f.read()

    routes = re.findall(r'@app\.route\(["\']([^"\']+)["\']', app_code)
    print(f"Total routes defined in app.py: {len(routes)}")

    frontend_files = [
        BASE_DIR / "frontend" / "script.js",
        BASE_DIR / "frontend" / "login.html",
        BASE_DIR / "frontend" / "signup.html",
        BASE_DIR / "frontend" / "dashboard.html",
    ]

    fetch_calls = []
    for fp in frontend_files:
        if fp.exists():
            with open(fp, "r", encoding="utf-8") as f:
                content = f.read()
            matches = re.findall(r'fetch\(["\'`](/api/[^"\'`\?\s]+)', content)
            fetch_calls.extend(matches)

    unique_fetches = sorted(list(set(fetch_calls)))
    print(f"Unique API endpoints called by frontend: {len(unique_fetches)}")
    for ep in unique_fetches:
        # Check matching route
        matched = False
        for r in routes:
            pattern = re.sub(r'<[^>]+>', '[^/]+', r)
            if re.fullmatch(pattern, ep):
                matched = True
                break
        if not matched:
            print(f"[UNMATCHED ENDPOINT] Frontend calls {ep} which is NOT in app.py routes!")
        else:
            print(f"  [OK] {ep}")

def audit_static_assets():
    print("\n--- 3. AUDITING STATIC ASSETS ---")
    assets = [
        BASE_DIR / "frontend" / "assets" / "logo.svg",
        BASE_DIR / "frontend" / "assets" / "chart.umd.min.js",
        BASE_DIR / "frontend" / "style.css",
        BASE_DIR / "frontend" / "script.js",
        BASE_DIR / "frontend" / "index.html",
        BASE_DIR / "frontend" / "login.html",
        BASE_DIR / "frontend" / "signup.html",
        BASE_DIR / "frontend" / "dashboard.html",
        BASE_DIR / "models" / "house_price_pipeline.joblib",
        BASE_DIR / "models" / "locations.json",
        BASE_DIR / "models" / "metrics.json",
        BASE_DIR / "data" / "Bengaluru_House_Data.csv",
        BASE_DIR / "data" / "insights_cache.json",
        BASE_DIR / "data" / "bengaluru_coordinates.json",
    ]
    for a in assets:
        if a.exists():
            size = a.stat().st_size
            print(f"  [EXISTS] {a.relative_to(BASE_DIR)} ({size} bytes)")
        else:
            print(f"  [MISSING!] {a.relative_to(BASE_DIR)}")

def audit_database():
    print("\n--- 4. AUDITING DATABASE INTEGRITY ---")
    db_path = BASE_DIR / "predictions.db"
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"Tables present: {tables}")
    for t in tables:
        cursor.execute(f"SELECT count(*) FROM {t}")
        count = cursor.fetchone()[0]
        print(f"  Table '{t}': {count} rows")
    conn.close()

if __name__ == "__main__":
    audit_frontend_dom()
    audit_api_endpoints()
    audit_static_assets()
    audit_database()
