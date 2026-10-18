"""
Database module for HomeValue AI.
Provides SQLite-based persistence for prediction history and user settings.
"""

import sqlite3
import os
from contextlib import contextmanager
from datetime import datetime
from config import Config


def get_db_path():
    """Return database file path."""
    return Config.DATABASE_PATH


@contextmanager
def get_db_connection():
    """Context manager for SQLite connections with row dict factory."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Initialize database tables and indexes."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Predictions history table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS prediction_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                location TEXT NOT NULL,
                total_sqft REAL NOT NULL,
                bhk INTEGER NOT NULL,
                bath INTEGER NOT NULL,
                predicted_price_lakhs REAL NOT NULL,
                predicted_price_rupees INTEGER NOT NULL,
                price_per_sqft REAL NOT NULL,
                model_name TEXT NOT NULL
            )
            """
        )
        # Index on timestamp and location for fast filtering
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_pred_timestamp ON prediction_history (timestamp DESC)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_pred_location ON prediction_history (location)"
        )

        # User preferences table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS user_preferences (
                pref_key TEXT PRIMARY KEY,
                pref_value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )


def save_prediction(
    location: str,
    total_sqft: float,
    bhk: int,
    bath: int,
    predicted_price_lakhs: float,
    predicted_price_rupees: int,
    price_per_sqft: float,
    model_name: str,
) -> dict:
    """Save a prediction result into history and return the inserted record."""
    timestamp = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO prediction_history (
                timestamp, location, total_sqft, bhk, bath,
                predicted_price_lakhs, predicted_price_rupees, price_per_sqft, model_name
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp,
                location,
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
        "timestamp": timestamp,
        "location": location,
        "total_sqft": total_sqft,
        "bhk": bhk,
        "bath": bath,
        "predicted_price_lakhs": round(float(predicted_price_lakhs), 2),
        "predicted_price_rupees": int(predicted_price_rupees),
        "price_per_sqft": round(float(price_per_sqft), 2),
        "model_name": model_name,
    }


def get_history(search=None, limit=100, offset=0) -> list:
    """Fetch prediction history with optional search by location."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if search:
            clean_search = search.strip()
            nospace_search = clean_search.replace(" ", "")
            query = """
                SELECT * FROM prediction_history
                WHERE location LIKE ? OR REPLACE(location, ' ', '') LIKE ?
                ORDER BY timestamp DESC
                LIMIT ? OFFSET ?
            """
            cursor.execute(query, (f"%{clean_search}%", f"%{nospace_search}%", limit, offset))
        else:
            query = """
                SELECT * FROM prediction_history
                ORDER BY timestamp DESC
                LIMIT ? OFFSET ?
            """
            cursor.execute(query, (limit, offset))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_history_count(search=None) -> int:
    """Count total records in prediction history."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if search:
            clean_search = search.strip()
            nospace_search = clean_search.replace(" ", "")
            cursor.execute(
                "SELECT COUNT(*) FROM prediction_history WHERE location LIKE ? OR REPLACE(location, ' ', '') LIKE ?",
                (f"%{clean_search}%", f"%{nospace_search}%"),
            )
        else:
            cursor.execute("SELECT COUNT(*) FROM prediction_history")
        return cursor.fetchone()[0]


def get_prediction_by_id(prediction_id: int):
    """Retrieve a single prediction by ID."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM prediction_history WHERE id = ?", (prediction_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def delete_prediction(prediction_id: int) -> bool:
    """Delete a specific prediction from history."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM prediction_history WHERE id = ?", (prediction_id,))
        return cursor.rowcount > 0


def clear_all_history() -> int:
    """Clear all records from prediction history."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM prediction_history")
        count = cursor.rowcount
    return count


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
