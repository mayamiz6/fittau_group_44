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

import rules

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


# ---------------------------------------------------------------------------
# Trainee: subscription and health declaration
# ---------------------------------------------------------------------------

@contextmanager
def transaction():
    """Several statements that are saved together, or not at all.

    The connection is in autocommit mode, so the transaction is opened explicitly.
    """
    connection = get_db()
    connection.start_transaction()
    try:
        yield
        connection.commit()
    except Exception:
        connection.rollback()
        raise


def lock_trainee(trainee_id):
    """Inside a transaction: other actions of the same trainee wait until it ends."""
    query("SELECT trainee_id FROM trainee WHERE trainee_id = %s FOR UPDATE", (trainee_id,))


def lock_workout(workout_number):
    """Inside a transaction: other registrations to this workout wait until it ends."""
    query("SELECT workout_number FROM workout WHERE workout_number = %s FOR UPDATE",
          (workout_number,))


def get_trainee(trainee_id, today):
    """Everything needed to decide whether the subscription is valid today."""
    return query_one(
        """
        SELECT t.trainee_id,
               t.admin_approval_status,
               t.health_declaration,
               (SELECT MAX(p.subscription_end_date)
                FROM subscription_purchase p
                WHERE p.trainee_id = t.trainee_id) AS last_end_date,
               (SELECT p.subscription_type
                FROM subscription_purchase p
                WHERE p.trainee_id = t.trainee_id
                ORDER BY p.subscription_end_date DESC
                LIMIT 1) AS last_type,
               EXISTS (SELECT 1
                       FROM subscription_purchase p
                       WHERE p.trainee_id = t.trainee_id
                         AND %s BETWEEN p.subscription_start_date
                                    AND p.subscription_end_date) AS has_current_purchase
        FROM trainee t
        WHERE t.trainee_id = %s
        """,
        (today, trainee_id),
    )


def sign_health_declaration(trainee_id):
    """Mark the health declaration as signed. There is no way back."""
    execute("UPDATE trainee SET health_declaration = TRUE WHERE trainee_id = %s", (trainee_id,))


def get_plan(subscription_type):
    """One plan with its current price, or None."""
    return query_one(
        """
        SELECT subscription_type, price, duration_months
        FROM subscription_plan
        WHERE subscription_type = %s
        """,
        (subscription_type,),
    )


def get_purchases(trainee_id):
    """All purchases of one trainee, the newest first."""
    return query(
        """
        SELECT subscription_type,
               purchase_date,
               subscription_start_date,
               subscription_end_date,
               amount_paid
        FROM subscription_purchase
        WHERE trainee_id = %s
        ORDER BY subscription_start_date DESC, purchase_number DESC
        """,
        (trainee_id,),
    )


def buy_subscription(trainee_id, subscription_type, shown_price, shown_start, today):
    """Save a purchase. Returns "bought", "not_approved" or "changed".

    shown_price and shown_start are the texts from the confirmation page. If they are
    no longer right, nothing is saved. A double click ends here too: after the first
    purchase the start date moves forward, so the second one does not match.
    """
    with transaction():
        lock_trainee(trainee_id)
        trainee = get_trainee(trainee_id, today)
        if trainee["admin_approval_status"] != "APPROVED":
            return "not_approved"
        plan = get_plan(subscription_type)
        start, end = rules.purchase_dates(trainee["last_end_date"], today,
                                          plan["duration_months"])
        if str(plan["price"]) != shown_price or start.isoformat() != shown_start:
            return "changed"
        insert(
            """
            INSERT INTO subscription_purchase
                (subscription_type, trainee_id, amount_paid, purchase_date,
                 subscription_start_date, subscription_end_date)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (subscription_type, trainee_id, plan["price"], today, start, end),
        )
    return "bought"


# ---------------------------------------------------------------------------
# Trainee: workouts and registrations
# ---------------------------------------------------------------------------

# One SELECT for all workout lists. It adds the places, and the registration of one
# trainee (my_status is NULL if there is none). Parameters: capacity, trainee ID.
WORKOUT_SELECT = """
    SELECT w.workout_number,
           w.workout_date,
           w.start_time,
           w.slot_type,
           tr.full_name AS trainer_name,
           ty.special_workout_type_number AS type_number,
           ty.workout_name,
           ty.difficulty_level,
           ty.registration_fee,
           COALESCE(ty.max_participants, %s) AS capacity,
           (SELECT COUNT(*)
            FROM registers_for r
            WHERE r.workout_number = w.workout_number
              AND r.registration_status = 'ACTIVE') AS registered,
           mine.registration_status AS my_status,
           mine.amount_paid AS my_amount
    FROM workout w
    JOIN trainer tr ON tr.trainer_id = w.trainer_id
    LEFT JOIN special_workout s ON s.workout_number = w.workout_number
    LEFT JOIN special_workout_type ty
           ON ty.special_workout_type_number = s.special_workout_type_number
    LEFT JOIN registers_for mine
           ON mine.workout_number = w.workout_number AND mine.trainee_id = %s
"""


def get_workouts(trainee_id, now, until):
    """Workouts with now < start <= until, by time."""
    rows = query(
        WORKOUT_SELECT + """
        WHERE TIMESTAMP(w.workout_date, w.start_time) > %s
          AND TIMESTAMP(w.workout_date, w.start_time) <= %s
        ORDER BY w.workout_date, w.start_time, w.slot_type
        """,
        (rules.REGULAR_CAPACITY, trainee_id, now, until),
    )
    return [rules.add_times(row) for row in rows]


def get_workout(trainee_id, workout_number):
    """One workout, or None."""
    row = query_one(WORKOUT_SELECT + "WHERE w.workout_number = %s",
                    (rules.REGULAR_CAPACITY, trainee_id, workout_number))
    return rules.add_times(row) if row else None


def get_registrations(trainee_id):
    """All workouts this trainee registered for, also canceled ones, by time."""
    rows = query(
        WORKOUT_SELECT + """
        WHERE mine.trainee_id IS NOT NULL
        ORDER BY w.workout_date, w.start_time
        """,
        (rules.REGULAR_CAPACITY, trainee_id),
    )
    return [rules.add_times(row) for row in rows]


def register_for_workout(trainee_id, workout_number, shown_cost, now):
    """Register for a workout. Returns "registered", "price_changed" or the problem.

    Both rows are locked before anything is checked, always in the same order. So two
    registrations at the same moment cannot both take the last place or the last quota.
    """
    with transaction():
        lock_trainee(trainee_id)
        lock_workout(workout_number)
        trainee = get_trainee(trainee_id, now.date())
        workout = get_workout(trainee_id, workout_number)
        registrations = get_registrations(trainee_id)

        problem = rules.registration_problem(trainee, workout, registrations, now)
        if problem:
            return problem
        cost = rules.workout_cost(workout, registrations)
        if str(cost) != shown_cost:
            return "price_changed"
        insert(
            """
            INSERT INTO registers_for
                (trainee_id, workout_number, registration_status, amount_paid)
            VALUES (%s, %s, 'ACTIVE', %s)
            """,
            (trainee_id, workout_number, cost),
        )
    return "registered"


def cancel_registration(trainee_id, workout_number, now):
    """Cancel the trainee's own registration. Returns "canceled", "started_cancel" or "not_active".

    The row stays, and amount_paid does not change.
    """
    with transaction():
        lock_trainee(trainee_id)
        lock_workout(workout_number)
        workout = get_workout(trainee_id, workout_number)
        if workout["my_status"] != "ACTIVE":
            return "not_active"
        if workout["start"] <= now:
            return "started_cancel"
        execute(
            """
            UPDATE registers_for
            SET registration_status = 'CANCELED'
            WHERE trainee_id = %s AND workout_number = %s
            """,
            (trainee_id, workout_number),
        )
    return "canceled"
