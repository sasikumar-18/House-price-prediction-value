"""
Database module for HomeValue AI.
Provides SQLite-based persistence for users, prediction history, and preferences
with multi-tenant isolation, safe schema migrations, and relational integrity.
"""

import sqlite3
import os
from contextlib import contextmanager
from datetime import datetime
from typing import Optional, Dict, List, Any
from config import Config


def get_db_path() -> str:
    """Return database file path."""
    return Config.DATABASE_PATH


@contextmanager
def get_db_connection():
    """Context manager for SQLite connections with row dict factory and foreign keys."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Initialize database tables, safe schema migrations, and indexes."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # 1. Users table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users (email)"
        )

        # 2. Predictions history table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS prediction_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                timestamp TEXT NOT NULL,
                location TEXT NOT NULL,
                property_type TEXT DEFAULT 'house',
                total_sqft REAL NOT NULL,
                bhk INTEGER NOT NULL,
                bath INTEGER NOT NULL,
                predicted_price_lakhs REAL NOT NULL,
                predicted_price_rupees INTEGER NOT NULL,
                price_per_sqft REAL NOT NULL,
                model_name TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )

        # 3. Safe Schema Migration: Ensure columns user_id and property_type exist
        cursor.execute("PRAGMA table_info(prediction_history)")
        columns = {row[1] for row in cursor.fetchall()}
        if "user_id" not in columns:
            cursor.execute("ALTER TABLE prediction_history ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE")
        if "property_type" not in columns:
            cursor.execute("ALTER TABLE prediction_history ADD COLUMN property_type TEXT DEFAULT 'house'")

        # 4. Indexes for fast multi-tenant querying, filtering, and sorting
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_pred_user ON prediction_history (user_id, timestamp DESC)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_pred_timestamp ON prediction_history (timestamp DESC)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_pred_location ON prediction_history (location)"
        )

        # 5. User preferences table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS user_preferences (
                pref_key TEXT PRIMARY KEY,
                pref_value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )


# =============================================================================
# User Account Operations
# =============================================================================

def create_user(full_name: str, email: str, password_hash: str) -> dict:
    """Create a new registered user in the database."""
    now = datetime.now().isoformat()
    clean_name = str(full_name).strip()
    clean_email = str(email).strip().lower()

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO users (full_name, email, password_hash, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (clean_name, clean_email, password_hash, now),
        )
        new_id = cursor.lastrowid

    return {
        "id": new_id,
        "full_name": clean_name,
        "email": clean_email,
        "created_at": now,
    }


def get_user_by_email(email: str) -> Optional[dict]:
    """Retrieve user record by email address (case-insensitive)."""
    if not email:
        return None
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ? COLLATE NOCASE", (str(email).strip().lower(),))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id: int) -> Optional[dict]:
    """Retrieve user record by primary key ID."""
    if user_id is None:
        return None
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (int(user_id),))
        row = cursor.fetchone()
        return dict(row) if row else None


def update_user_profile(user_id: int, full_name: str) -> bool:
    """Update user's display name."""
    if not user_id or not full_name:
        return False
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET full_name = ? WHERE id = ?", (str(full_name).strip(), int(user_id)))
        return cursor.rowcount > 0


# =============================================================================
# Prediction Record Formatting & Helpers
# =============================================================================

def _format_prediction_record(row) -> dict:
    """Standardize prediction record with unified aliases."""
    d = dict(row)
    d["area_sqft"] = d.get("total_sqft")
    d["bathrooms"] = d.get("bath")
    d["predicted_price"] = d.get("predicted_price_lakhs")
    d["model_version"] = d.get("model_name")
    d["created_at"] = d.get("timestamp")
    d["property_type"] = d.get("property_type") or "house"
    return d


# =============================================================================
# Prediction History Persistence & Multi-Tenant Queries
# =============================================================================

def save_prediction(
    location: str,
    total_sqft: float,
    bhk: int,
    bath: int,
    predicted_price_lakhs: float,
    predicted_price_rupees: int,
    price_per_sqft: float,
    model_name: str,
    user_id: Optional[int] = None,
    property_type: str = "house",
) -> dict:
    """Save a prediction result into history associated with optional user_id."""
    timestamp = datetime.now().isoformat()
    uid = int(user_id) if user_id is not None else None
    prop_type = str(property_type or "house")

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO prediction_history (
                user_id, timestamp, location, property_type, total_sqft, bhk, bath,
                predicted_price_lakhs, predicted_price_rupees, price_per_sqft, model_name
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                timestamp,
                location,
                prop_type,
                round(float(total_sqft), 2),
                int(bhk),
                int(bath),
                round(float(predicted_price_lakhs), 2),
                int(predicted_price_rupees),
                round(float(price_per_sqft), 2),
                str(model_name),
            ),
        )
        new_id = cursor.lastrowid

    return {
        "id": new_id,
        "user_id": uid,
        "timestamp": timestamp,
        "created_at": timestamp,
        "location": location,
        "property_type": prop_type,
        "total_sqft": total_sqft,
        "area_sqft": total_sqft,
        "bhk": bhk,
        "bath": bath,
        "bathrooms": bath,
        "predicted_price_lakhs": round(float(predicted_price_lakhs), 2),
        "predicted_price_rupees": int(predicted_price_rupees),
        "predicted_price": round(float(predicted_price_lakhs), 2),
        "price_per_sqft": round(float(price_per_sqft), 2),
        "model_name": model_name,
        "model_version": model_name,
    }


def _build_history_filter(
    user_id: Optional[int] = None,
    search: Optional[str] = None,
    location: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
):
    """Construct dynamic WHERE clauses and parameter list with strict tenant isolation."""
    clauses = []
    params = []

    # Strict multi-tenant isolation when user_id is provided
    if user_id is not None:
        clauses.append("user_id = ?")
        params.append(int(user_id))

    if search and search.strip():
        clean_search = search.strip()
        nospace_search = clean_search.replace(" ", "")
        clauses.append("(location LIKE ? OR REPLACE(location, ' ', '') LIKE ?)")
        params.extend([f"%{clean_search}%", f"%{nospace_search}%"])

    if location and location.strip() and location.strip() != "all":
        clauses.append("location = ?")
        params.append(location.strip())

    if date_from and date_from.strip():
        clauses.append("timestamp >= ?")
        params.append(date_from.strip())

    if date_to and date_to.strip():
        d_to = date_to.strip()
        if len(d_to) == 10:
            d_to += "T23:59:59"
        clauses.append("timestamp <= ?")
        params.append(d_to)

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return where_sql, params


def get_history(
    user_id: Optional[int] = None,
    search: Optional[str] = None,
    location: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    sort_by: str = "timestamp",
    sort_order: str = "desc",
    limit: int = 50,
    offset: int = 0,
) -> List[dict]:
    """Fetch prediction history filtered by user_id and parameters with pagination."""
    where_sql, params = _build_history_filter(
        user_id=user_id, search=search, location=location, date_from=date_from, date_to=date_to
    )
    allowed_sort_columns = {
        "timestamp": "timestamp",
        "created_at": "timestamp",
        "location": "location",
        "total_sqft": "total_sqft",
        "area_sqft": "total_sqft",
        "predicted_price_lakhs": "predicted_price_lakhs",
        "predicted_price": "predicted_price_lakhs",
        "price_per_sqft": "price_per_sqft",
    }
    sort_col = allowed_sort_columns.get(sort_by, "timestamp")
    sort_dir = "ASC" if str(sort_order).lower() == "asc" else "DESC"

    query = f"""
        SELECT * FROM prediction_history
        {where_sql}
        ORDER BY {sort_col} {sort_dir}
        LIMIT ? OFFSET ?
    """
    params.extend([limit, offset])

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [_format_prediction_record(row) for row in rows]


def get_history_count(
    user_id: Optional[int] = None,
    search: Optional[str] = None,
    location: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> int:
    """Count total records matching current history filter criteria."""
    where_sql, params = _build_history_filter(
        user_id=user_id, search=search, location=location, date_from=date_from, date_to=date_to
    )
    query = f"SELECT COUNT(*) FROM prediction_history {where_sql}"
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchone()[0]


def get_distinct_history_locations(user_id: Optional[int] = None) -> List[str]:
    """Return sorted distinct localities recorded in prediction history for user or all."""
    query = "SELECT DISTINCT location FROM prediction_history"
    params = []
    if user_id is not None:
        query += " WHERE user_id = ?"
        params.append(int(user_id))
    query += " ORDER BY location ASC"

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return [row[0] for row in cursor.fetchall() if row[0]]


def get_prediction_by_id(prediction_id: int, user_id: Optional[int] = None) -> Optional[dict]:
    """
    Retrieve a single prediction by ID.
    If user_id is provided, strictly enforces ownership (IDOR protection).
    """
    query = "SELECT * FROM prediction_history WHERE id = ?"
    params = [int(prediction_id)]
    if user_id is not None:
        query += " AND user_id = ?"
        params.append(int(user_id))

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        row = cursor.fetchone()
        return _format_prediction_record(row) if row else None


def delete_prediction(prediction_id: int, user_id: Optional[int] = None) -> bool:
    """
    Delete a specific prediction from history.
    If user_id is provided, strictly enforces ownership (IDOR protection).
    """
    query = "DELETE FROM prediction_history WHERE id = ?"
    params = [int(prediction_id)]
    if user_id is not None:
        query += " AND user_id = ?"
        params.append(int(user_id))

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return cursor.rowcount > 0


def clear_all_history(user_id: Optional[int] = None) -> int:
    """
    Clear history records.
    If user_id is provided, deletes ONLY that user's records.
    """
    query = "DELETE FROM prediction_history"
    params = []
    if user_id is not None:
        query += " WHERE user_id = ?"
        params.append(int(user_id))

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return cursor.rowcount


def get_user_stats(user_id: int) -> dict:
    """Compute executive analytics and statistics for user's dashboard."""
    uid = int(user_id)
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Aggregated stats
        cursor.execute(
            """
            SELECT
                COUNT(*) as total_predictions,
                COALESCE(MAX(predicted_price_lakhs), 0) as max_price_lakhs,
                COALESCE(AVG(price_per_sqft), 0) as avg_pps,
                COALESCE(AVG(total_sqft), 0) as avg_sqft
            FROM prediction_history
            WHERE user_id = ?
            """,
            (uid,),
        )
        agg = cursor.fetchone()

        # Top monitored locality
        cursor.execute(
            """
            SELECT location, COUNT(*) as cnt
            FROM prediction_history
            WHERE user_id = ?
            GROUP BY location
            ORDER BY cnt DESC
            LIMIT 1
            """,
            (uid,),
        )
        top_loc_row = cursor.fetchone()
        top_location = top_loc_row[0] if top_loc_row else "None yet"

        # Most recent predictions
        cursor.execute(
            """
            SELECT * FROM prediction_history
            WHERE user_id = ?
            ORDER BY timestamp DESC
            LIMIT 5
            """,
            (uid,),
        )
        recent_rows = cursor.fetchall()
        recent_preds = [_format_prediction_record(r) for r in recent_rows]

    return {
        "total_predictions": agg["total_predictions"] if agg else 0,
        "max_price_lakhs": round(agg["max_price_lakhs"], 2) if agg else 0.0,
        "avg_pps": round(agg["avg_pps"], 2) if agg else 0.0,
        "avg_sqft": round(agg["avg_sqft"], 1) if agg else 0.0,
        "top_location": top_location,
        "recent_predictions": recent_preds,
    }


# =============================================================================
# User Preferences (Theme, Settings)
# =============================================================================

def set_user_preference(key: str, value: str):
    """Store or update user preference."""
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO user_preferences (pref_key, pref_value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(pref_key) DO UPDATE SET
                pref_value = excluded.pref_value,
                updated_at = excluded.updated_at
            """,
            (key, value, now),
        )


def get_user_preference(key: str, default=None):
    """Retrieve stored user preference."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT pref_value FROM user_preferences WHERE pref_key = ?", (key,))
        row = cursor.fetchone()
        return row["pref_value"] if row else default
