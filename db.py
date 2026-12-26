"""Database access for the FITTAU site (MySQL).

All SQL lives in this file. Rules:
- Connection settings come from .env (never hard-coded).
- Parameterized queries only: values are passed separately, never pasted into SQL.
- Every connection and cursor is closed, also when a query fails.
- This step is read only: SELECT queries only.
"""

import os

import mysql.connector
from dotenv import load_dotenv

# Read DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME from the .env file next to this one.
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

# Seconds to wait for MySQL before giving up, so the page does not hang.
CONNECTION_TIMEOUT = 5


class DatabaseUnavailable(Exception):
    """Raised when MySQL cannot be reached or a query fails."""


def get_connection():
    """Open a new connection using the settings from .env."""
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "fittau"),
        connection_timeout=CONNECTION_TIMEOUT,
    )


def fetch_all(sql, params=()):
    """Run one SELECT and return its rows as a list of dicts.

    The connection is always closed. Any connection or query error is raised
    as DatabaseUnavailable, so callers handle a single error type.
    """
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchall()
    except (mysql.connector.Error, ValueError) as error:
        # ValueError covers a bad DB_PORT value in .env.
        raise DatabaseUnavailable(str(error)) from error
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


# ---------------------------------------------------------------------------
# Queries used by the pages
# ---------------------------------------------------------------------------

def get_special_workout_types():
    """All special workout types, in ID order."""
    return fetch_all(
        """
        SELECT special_workout_type_number,
               workout_name,
               difficulty_level,
               max_participants,
               registration_fee
        FROM special_workout_type
        ORDER BY special_workout_type_number
        """
    )


def get_subscription_plans():
    """Subscription plans with their current price, shortest plan first."""
    return fetch_all(
        """
        SELECT subscription_type,
               price,
               duration_months
        FROM subscription_plan
        ORDER BY duration_months
        """
    )
