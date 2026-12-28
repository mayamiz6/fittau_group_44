"""Database access for the FITTAU site (MySQL).

All SQL lives in this file. Rules:
- Connection settings come from .env (never hard-coded).
- Parameterized queries only: values are passed separately, never pasted into SQL.
- Each request opens at most one connection. It is kept in flask.g and closed at the end.
"""

import os
from contextlib import contextmanager

import mysql.connector
from dotenv import load_dotenv
from flask import g

# Read DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME from the .env file next to this one.
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

# Short names, so main.py does not need to know about the MySQL library.
DatabaseError = mysql.connector.Error               # any connection or query error
DuplicateError = mysql.connector.IntegrityError     # for example, an email that already exists


# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------

def get_db():
    """Return the connection of this request, and open it on first use."""
    if "db" not in g:
        g.db = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "3306"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "fittau"),
            autocommit=True,
            connection_timeout=5,  # seconds, so the page does not hang
        )
    return g.db


def close_db(error=None):
    """Close the connection at the end of the request, if one was opened."""
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_app(app):
    """Tell Flask to call close_db after every request."""
    app.teardown_appcontext(close_db)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@contextmanager
def get_cursor():
    """Give a cursor that returns rows as dicts, and always close it."""
    cursor = get_db().cursor(dictionary=True)
    try:
        yield cursor
    finally:
        cursor.close()


def query(sql, params=()):
    """Run a SELECT and return all rows."""
    with get_cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def query_one(sql, params=()):
    """Run a SELECT and return the first row, or None."""
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    """Run an UPDATE or DELETE and return how many rows changed."""
    with get_cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.rowcount


def insert(sql, params=()):
    """Run an INSERT and return the new AUTO_INCREMENT id (0 if the table has none)."""
    with get_cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.lastrowid


# ---------------------------------------------------------------------------
# Workout types and plans
# ---------------------------------------------------------------------------

def get_special_workout_types():
    """All special workout types, in ID order."""
    return query(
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
    return query(
        """
        SELECT subscription_type,
               price,
               duration_months
        FROM subscription_plan
        ORDER BY duration_months
        """
    )


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

def get_user_by_email(email):
    """The ID and password hash for the login check, or None."""
    return query_one(
        "SELECT id_number, password FROM users WHERE email = %s",
        (email,),
    )


def get_user(id_number):
    """Name, role and approval status of one user, or None.

    A user is an admin if their ID is in the admin table, otherwise a trainee.
    """
    return query_one(
        """
        SELECT u.id_number,
               u.full_name,
               t.admin_approval_status,
               IF(a.admin_id IS NULL, 'trainee', 'admin') AS role
        FROM users u
        LEFT JOIN admin a ON a.admin_id = u.id_number
        LEFT JOIN trainee t ON t.trainee_id = u.id_number
        WHERE u.id_number = %s
        """,
        (id_number,),
    )


def id_exists(id_number):
    """True if this ID number is already registered."""
    return query_one("SELECT 1 FROM users WHERE id_number = %s", (id_number,)) is not None


def email_exists(email):
    """True if this email is already registered."""
    return query_one("SELECT 1 FROM users WHERE email = %s", (email,)) is not None


def create_trainee(user, password_hash, registration_date):
    """Insert a new PENDING trainee into users and trainee, in one transaction.

    If either insert fails, neither row is saved and the error is raised again.
    """
    connection = get_db()
    connection.start_transaction()
    try:
        insert(
            """
            INSERT INTO users
                (id_number, full_name, phone_number, birth_date, password, email)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (user["id_number"], user["full_name"], user["phone_number"],
             user["birth_date"], password_hash, user["email"]),
        )
        insert(
            """
            INSERT INTO trainee
                (trainee_id, health_declaration, system_registration_date,
                 admin_approval_status, city, street, house_number)
            VALUES (%s, %s, %s, 'PENDING', %s, %s, %s)
            """,
            (user["id_number"], user["health_declaration"], registration_date,
             user["city"], user["street"], user["house_number"]),
        )
        connection.commit()
    except DatabaseError:
        connection.rollback()
        raise


# ---------------------------------------------------------------------------
# Admin approval
# ---------------------------------------------------------------------------

def get_pending_trainees():
    """Trainees waiting for approval, the longest waiting first."""
    return query(
        """
        SELECT t.trainee_id,
               u.full_name,
               u.phone_number,
               u.email,
               t.system_registration_date,
               t.health_declaration
        FROM trainee t
        JOIN users u ON u.id_number = t.trainee_id
        WHERE t.admin_approval_status = 'PENDING'
        ORDER BY t.system_registration_date, u.full_name
        """
    )


def approve_trainee(trainee_id):
    """Approve one waiting trainee. Returns 1, or 0 if there was nobody to approve."""
    return execute(
        """
        UPDATE trainee
        SET admin_approval_status = 'APPROVED'
        WHERE trainee_id = %s AND admin_approval_status = 'PENDING'
        """,
        (trainee_id,),
    )
