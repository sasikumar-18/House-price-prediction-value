"""
Shared pytest fixtures and test lifecycle hooks for HomeValue AI.
Ensures test idempotency and database isolation without touching legacy records.
"""

import pytest
from database import get_db_connection, init_db


@pytest.fixture(autouse=True)
def clean_test_state():
    """Clean up test users and test prediction history before and after each test."""
    init_db()
    with get_db_connection() as conn:
        conn.execute("DELETE FROM prediction_history WHERE user_id IS NOT NULL")
        conn.execute("DELETE FROM users WHERE email LIKE '%@example.com'")

    yield

    with get_db_connection() as conn:
        conn.execute("DELETE FROM prediction_history WHERE user_id IS NOT NULL")
        conn.execute("DELETE FROM users WHERE email LIKE '%@example.com'")
