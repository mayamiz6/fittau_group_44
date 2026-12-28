"""Database access for the FITTAU site (MySQL).

All SQL lives in this file. Rules:
- Connection settings come from .env (never hard-coded).
- Parameterized queries only: values are passed separately, never pasted into SQL.
- Each request opens at most one connection. It is kept in flask.g and closed at the end.
"""

import os
from contextlib import contextmanager
from datetime import timedelta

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


def lock_special_type(type_number):
    """Inside a transaction: registering for a workout of this type, and changing the
    type's max participants, wait for each other. So the places cannot be exceeded."""
    query(
        """
        SELECT special_workout_type_number
        FROM special_workout_type
        WHERE special_workout_type_number = %s
        FOR UPDATE
        """,
        (type_number,),
    )


def lock_special_type_of(workout_number):
    """The same lock as lock_special_type, found by workout. Regular workouts have none."""
    query(
        """
        SELECT ty.special_workout_type_number
        FROM special_workout s
        JOIN special_workout_type ty
          ON ty.special_workout_type_number = s.special_workout_type_number
        WHERE s.workout_number = %s
        FOR UPDATE
        """,
        (workout_number,),
    )


# One SELECT for the subscription details of trainees. Parameter: today.
TRAINEE_SELECT = """
        SELECT t.trainee_id,
               u.full_name,
               u.phone_number,
               u.email,
               u.birth_date,
               t.city,
               t.street,
               t.house_number,
               t.system_registration_date,
               t.admin_approval_status,
               t.health_declaration,
               (SELECT MIN(p.subscription_start_date)
                FROM subscription_purchase p
                WHERE p.trainee_id = t.trainee_id) AS first_start_date,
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
        JOIN users u ON u.id_number = t.trainee_id
"""


def get_trainee(trainee_id, today):
    """Everything needed to decide whether the subscription is valid today."""
    return query_one(TRAINEE_SELECT + "WHERE t.trainee_id = %s", (today, trainee_id))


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

    The rows are locked before anything is checked, always in the same order. So two
    registrations at the same moment cannot both take the last place or the last quota,
    and an admin cannot lower the max participants in the middle (see lock_special_type).
    """
    with transaction():
        lock_trainee(trainee_id)
        lock_workout(workout_number)
        lock_special_type_of(workout_number)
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


# ---------------------------------------------------------------------------
# Admin: home page numbers and trainees
# ---------------------------------------------------------------------------

def count_pending():
    """How many trainees wait for approval."""
    return query_one(
        "SELECT COUNT(*) AS total FROM trainee WHERE admin_approval_status = 'PENDING'"
    )["total"]


def get_approved_trainees(today):
    """All approved trainees, by the end of their last subscription. Never purchased first."""
    return query(
        TRAINEE_SELECT + """
        WHERE t.admin_approval_status = 'APPROVED'
        ORDER BY last_end_date, u.full_name
        """,
        (today,),
    )


def get_subscription_income(first_day, last_day):
    """Money from subscriptions, by purchase date."""
    return query_one(
        """
        SELECT COALESCE(SUM(amount_paid), 0) AS total
        FROM subscription_purchase
        WHERE purchase_date BETWEEN %s AND %s
        """,
        (first_day, last_day),
    )["total"]


# ---------------------------------------------------------------------------
# Admin: schedule
# ---------------------------------------------------------------------------

def get_fixed_slots():
    """The 26 fixed slots of a week."""
    return query(
        """
        SELECT day_of_week, start_time, slot_type
        FROM fixed_slot
        ORDER BY day_of_week, start_time, slot_type
        """
    )


def get_workouts_by_date(first_day, last_day):
    """All workouts between two dates (both included), by time."""
    rows = query(
        WORKOUT_SELECT + """
        WHERE w.workout_date BETWEEN %s AND %s
        ORDER BY w.workout_date, w.start_time, w.slot_type
        """,
        (rules.REGULAR_CAPACITY, None, first_day, last_day),
    )
    return [rules.add_times(row) for row in rows]


def get_taken_slots(first_day):
    """A set of (start, slot type) of every workout from this day on."""
    rows = query(
        "SELECT workout_date, start_time, slot_type FROM workout WHERE workout_date >= %s",
        (first_day,),
    )
    return {(rules.add_times(row)["start"], row["slot_type"]) for row in rows}


def get_workout_staff(workout_number):
    """The trainer of a workout, and the admin who scheduled it."""
    return query_one(
        """
        SELECT w.trainer_id,
               tr.phone_number AS trainer_phone,
               tr.removal_date,
               u.full_name AS admin_name
        FROM workout w
        JOIN trainer tr ON tr.trainer_id = w.trainer_id
        JOIN users u ON u.id_number = w.admin_id
        WHERE w.workout_number = %s
        """,
        (workout_number,),
    )


def get_participants(workout_number):
    """Everyone who registered for a workout: active first, then canceled."""
    return query(
        """
        SELECT r.trainee_id,
               u.full_name,
               u.phone_number,
               r.registration_status,
               r.amount_paid
        FROM registers_for r
        JOIN users u ON u.id_number = r.trainee_id
        WHERE r.workout_number = %s
        ORDER BY r.registration_status = 'CANCELED', u.full_name
        """,
        (workout_number,),
    )


def get_available_trainers(type_number=None):
    """Trainers who were not removed. With a type: only those certified for it."""
    return query(
        """
        SELECT tr.trainer_id, tr.full_name, tr.phone_number
        FROM trainer tr
        WHERE tr.removal_date IS NULL
          AND (%s IS NULL
               OR EXISTS (SELECT 1
                          FROM certified_for c
                          WHERE c.trainer_id = tr.trainer_id
                            AND c.special_workout_type_number = %s))
        ORDER BY tr.full_name
        """,
        (type_number, type_number),
    )


def is_available_trainer(trainer_id, type_number):
    """True if this trainer can be chosen now for this type (None = regular workout)."""
    return any(t["trainer_id"] == trainer_id for t in get_available_trainers(type_number))


def get_types_with_trainers():
    """Special types that have at least one active certified trainer."""
    return [t for t in get_special_workout_types()
            if get_available_trainers(t["special_workout_type_number"])]


def lock_trainer(trainer_id):
    """Inside a transaction: other changes that involve this trainer wait until it ends."""
    query("SELECT trainer_id FROM trainer WHERE trainer_id = %s FOR UPDATE", (trainer_id,))


def schedule_workout(slot, start, type_number, trainer_id, admin_id):
    """Save a workout in a fixed slot. Returns "scheduled", "taken" or "bad_trainer".

    slot is a row of get_fixed_slots, and type_number is None for a regular workout.
    If two admins save the same slot at once, the unique key raises DuplicateError.
    """
    with transaction():
        lock_trainer(trainer_id)
        if not is_available_trainer(trainer_id, type_number):
            return "bad_trainer"
        if (start, slot["slot_type"]) in get_taken_slots(start.date()):
            return "taken"
        workout_number = insert(
            """
            INSERT INTO workout
                (trainer_id, admin_id, workout_date, day_of_week, start_time, slot_type)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (trainer_id, admin_id, start.date(), slot["day_of_week"],
             slot["start_time"], slot["slot_type"]),
        )
        if slot["slot_type"] == "REGULAR":
            insert("INSERT INTO regular_workout (workout_number) VALUES (%s)",
                   (workout_number,))
        else:
            insert(
                """
                INSERT INTO special_workout (workout_number, special_workout_type_number)
                VALUES (%s, %s)
                """,
                (workout_number, type_number),
            )
    return "scheduled"


def replace_trainer(workout_number, trainer_id, admin_id, now):
    """Replace the trainer of a future workout. The registrations do not change.

    Returns "replaced", "workout_started" or "bad_trainer".
    """
    with transaction():
        lock_workout(workout_number)
        lock_trainer(trainer_id)
        workout = get_workout(None, workout_number)
        if workout["start"] <= now:
            return "workout_started"
        if (not is_available_trainer(trainer_id, workout["type_number"])
                or trainer_id == get_workout_staff(workout_number)["trainer_id"]):
            return "bad_trainer"
        execute("UPDATE workout SET trainer_id = %s, admin_id = %s WHERE workout_number = %s",
                (trainer_id, admin_id, workout_number))
    return "replaced"


def change_workout_type(workout_number, type_number, trainer_id, admin_id, now):
    """Change the type and the trainer of a future special workout.

    Returns "type_changed", "workout_started", "has_active" or "bad_trainer".
    A registration locks the same workout row, so nobody can register in the middle.
    """
    with transaction():
        lock_workout(workout_number)
        lock_trainer(trainer_id)
        workout = get_workout(None, workout_number)
        if workout["start"] <= now:
            return "workout_started"
        if workout["registered"] > 0:
            return "has_active"
        if not is_available_trainer(trainer_id, type_number):
            return "bad_trainer"
        execute(
            """
            UPDATE special_workout
            SET special_workout_type_number = %s
            WHERE workout_number = %s
            """,
            (type_number, workout_number),
        )
        execute("UPDATE workout SET trainer_id = %s, admin_id = %s WHERE workout_number = %s",
                (trainer_id, admin_id, workout_number))
    return "type_changed"


# ---------------------------------------------------------------------------
# Admin: trainers
# ---------------------------------------------------------------------------

def get_trainers(now):
    """All trainers, with their certifications and number of future workouts."""
    return query(
        """
        SELECT tr.trainer_id,
               tr.full_name,
               tr.phone_number,
               tr.birth_date,
               tr.removal_date,
               (SELECT GROUP_CONCAT(ty.workout_name ORDER BY ty.workout_name SEPARATOR ', ')
                FROM certified_for c
                JOIN special_workout_type ty
                  ON ty.special_workout_type_number = c.special_workout_type_number
                WHERE c.trainer_id = tr.trainer_id) AS certifications,
               (SELECT COUNT(*)
                FROM workout w
                WHERE w.trainer_id = tr.trainer_id
                  AND TIMESTAMP(w.workout_date, w.start_time) > %s) AS future_workouts
        FROM trainer tr
        ORDER BY tr.full_name
        """,
        (now,),
    )


def get_trainer(trainer_id):
    """One trainer, also a removed one, or None."""
    return query_one(
        """
        SELECT trainer_id, full_name, phone_number, birth_date, removal_date
        FROM trainer
        WHERE trainer_id = %s
        """,
        (trainer_id,),
    )


def get_certifications(trainer_id):
    """The numbers of the special types this trainer is certified for."""
    rows = query(
        "SELECT special_workout_type_number AS number FROM certified_for WHERE trainer_id = %s",
        (trainer_id,),
    )
    return {row["number"] for row in rows}


def get_future_workouts(trainer_id, now):
    """The workouts of one trainer that have not started, by time."""
    rows = query(
        WORKOUT_SELECT + """
        WHERE w.trainer_id = %s
          AND TIMESTAMP(w.workout_date, w.start_time) > %s
        ORDER BY w.workout_date, w.start_time
        """,
        (rules.REGULAR_CAPACITY, None, trainer_id, now),
    )
    return [rules.add_times(row) for row in rows]


def add_certifications(trainer_id, type_numbers):
    """Add one certified_for row for each type."""
    for number in type_numbers:
        insert(
            """
            INSERT INTO certified_for (trainer_id, special_workout_type_number)
            VALUES (%s, %s)
            """,
            (trainer_id, number),
        )


def create_trainer(trainer, type_numbers):
    """Add a trainer with certifications, in one transaction."""
    with transaction():
        insert(
            """
            INSERT INTO trainer (trainer_id, full_name, phone_number, birth_date)
            VALUES (%s, %s, %s, %s)
            """,
            (trainer["trainer_id"], trainer["full_name"], trainer["phone_number"],
             trainer["birth_date"]),
        )
        add_certifications(trainer["trainer_id"], type_numbers)


def update_trainer(trainer, type_numbers, now):
    """Save details and certifications. Returns "saved", "removed" or "certification_locked".

    A certification with a future workout of that type cannot be removed: nothing is saved.
    """
    trainer_id = trainer["trainer_id"]
    with transaction():
        lock_trainer(trainer_id)
        if get_trainer(trainer_id)["removal_date"] is not None:
            return "removed"
        current = get_certifications(trainer_id)
        locked = {w["type_number"] for w in get_future_workouts(trainer_id, now)}
        if (current & locked) - type_numbers:
            return "certification_locked"
        execute(
            """
            UPDATE trainer
            SET full_name = %s, phone_number = %s, birth_date = %s
            WHERE trainer_id = %s
            """,
            (trainer["full_name"], trainer["phone_number"], trainer["birth_date"], trainer_id),
        )
        for number in current - type_numbers:
            execute(
                """
                DELETE FROM certified_for
                WHERE trainer_id = %s AND special_workout_type_number = %s
                """,
                (trainer_id, number),
            )
        add_certifications(trainer_id, type_numbers - current)
    return "saved"


def remove_trainer(trainer_id, today):
    """Mark a trainer as removed. No row is deleted, and the workouts stay."""
    return execute(
        "UPDATE trainer SET removal_date = %s WHERE trainer_id = %s AND removal_date IS NULL",
        (today, trainer_id),
    )


# ---------------------------------------------------------------------------
# Admin: special types and plan prices
# ---------------------------------------------------------------------------

def get_special_type(type_number):
    """One special type, or None."""
    return query_one(
        """
        SELECT special_workout_type_number, workout_name, difficulty_level,
               max_participants, registration_fee
        FROM special_workout_type
        WHERE special_workout_type_number = %s
        """,
        (type_number,),
    )


def get_highest_registration(type_number, now):
    """The largest number of active registrations in one future workout of this type."""
    return query_one(
        """
        SELECT COALESCE(MAX(counts.total), 0) AS highest
        FROM (SELECT COUNT(*) AS total
              FROM special_workout s
              JOIN workout w ON w.workout_number = s.workout_number
              JOIN registers_for r ON r.workout_number = w.workout_number
              WHERE s.special_workout_type_number = %s
                AND r.registration_status = 'ACTIVE'
                AND TIMESTAMP(w.workout_date, w.start_time) > %s
              GROUP BY w.workout_number) AS counts
        """,
        (type_number, now),
    )["highest"]


def create_special_type(name, difficulty, max_participants, price):
    """Add a special type. An existing name raises DuplicateError."""
    insert(
        """
        INSERT INTO special_workout_type
            (workout_name, difficulty_level, max_participants, registration_fee)
        VALUES (%s, %s, %s, %s)
        """,
        (name, difficulty, max_participants, price),
    )


def update_special_type(type_number, name, difficulty, max_participants, price, now):
    """Save a special type. Returns 0 if saved, or the lowest max participants allowed.

    register_for_workout locks this same row before it counts the places, so a
    registration and a lower limit can never be saved together. Past payments are not touched.
    """
    with transaction():
        lock_special_type(type_number)
        highest = get_highest_registration(type_number, now)
        if max_participants < highest:
            return highest
        execute(
            """
            UPDATE special_workout_type
            SET workout_name = %s, difficulty_level = %s,
                max_participants = %s, registration_fee = %s
            WHERE special_workout_type_number = %s
            """,
            (name, difficulty, max_participants, price, type_number),
        )
    return 0


def update_plan_price(subscription_type, price):
    """Change the price of a plan. Past purchases keep what was paid."""
    execute("UPDATE subscription_plan SET price = %s WHERE subscription_type = %s",
            (price, subscription_type))


# ---------------------------------------------------------------------------
# Admin: reports. Read-only.
# ---------------------------------------------------------------------------

# One row for each held workout, with its registrations already counted. It starts from
# workout with LEFT JOIN, so a workout without registrations is here too, with zeros.
# The reports group these rows again, so no workout is counted twice.
# Parameters: see held_parameters.
HELD_WORKOUTS = """
    SELECT w.workout_number,
           w.trainer_id,
           w.day_of_week,
           w.start_time,
           w.slot_type,
           COALESCE(ty.max_participants, %s) AS places,
           COALESCE(SUM(r.registration_status = 'ACTIVE'), 0) AS active,
           COALESCE(SUM(r.registration_status = 'CANCELED'), 0) AS canceled,
           COALESCE(SUM(r.amount_paid), 0) AS paid
    FROM workout w
    LEFT JOIN special_workout s ON s.workout_number = w.workout_number
    LEFT JOIN special_workout_type ty
           ON ty.special_workout_type_number = s.special_workout_type_number
    LEFT JOIN registers_for r ON r.workout_number = w.workout_number
    WHERE w.workout_date BETWEEN %s AND %s
      AND TIMESTAMP(w.workout_date, w.start_time) <= %s
    GROUP BY w.workout_number, ty.max_participants
"""


def held_parameters(first_day, last_day, now):
    """The parameters of HELD_WORKOUTS. Held = ended, so it started 60 minutes ago or more."""
    started_until = now - timedelta(minutes=rules.WORKOUT_DURATION_MINUTES)
    return (rules.REGULAR_CAPACITY, first_day, last_day, started_until)


def get_held_totals(first_day, last_day, now):
    """All the held workouts of a period in one row.

    special_paid includes canceled registrations, because there is no refund.
    """
    return query_one(
        """
        SELECT COUNT(*) AS held,
               COALESCE(SUM(h.active), 0) AS active,
               COALESCE(SUM(h.canceled), 0) AS canceled,
               COALESCE(SUM(h.places), 0) AS places,
               COALESCE(SUM(CASE WHEN h.slot_type = 'SPECIAL' THEN h.paid END), 0)
                   AS special_paid
        FROM (""" + HELD_WORKOUTS + """) AS h
        """,
        held_parameters(first_day, last_day, now),
    )


def get_slot_totals(first_day, last_day, now):
    """Report 1: held workouts, active registrations and places of each fixed slot."""
    return query(
        """
        SELECT h.day_of_week,
               h.start_time,
               h.slot_type,
               COUNT(*) AS held,
               SUM(h.active) AS active,
               SUM(h.places) AS places
        FROM (""" + HELD_WORKOUTS + """) AS h
        GROUP BY h.day_of_week, h.start_time, h.slot_type
        """,
        held_parameters(first_day, last_day, now),
    )


def get_held_registrations(first_day, last_day, now):
    """Report 2: every active registration to a held workout, with the birth date."""
    rows = query(
        """
        SELECT r.trainee_id,
               r.amount_paid,
               u.birth_date,
               w.workout_date,
               w.start_time,
               w.slot_type
        FROM (""" + HELD_WORKOUTS + """) AS h
        JOIN workout w ON w.workout_number = h.workout_number
        JOIN registers_for r ON r.workout_number = h.workout_number
        JOIN users u ON u.id_number = r.trainee_id
        WHERE r.registration_status = 'ACTIVE'
        """,
        held_parameters(first_day, last_day, now),
    )
    return [rules.add_times(row) for row in rows]


def get_trainer_totals(first_day, last_day, now):
    """Report 3: regular and special workouts of each trainer who held any, also removed."""
    return query(
        """
        SELECT tr.trainer_id,
               tr.full_name,
               tr.removal_date,
               SUM(h.slot_type = 'REGULAR') AS regular,
               SUM(h.slot_type = 'SPECIAL') AS special,
               SUM(CASE WHEN h.slot_type = 'REGULAR' THEN h.active ELSE 0 END)
                   AS regular_active,
               SUM(CASE WHEN h.slot_type = 'SPECIAL' THEN h.active ELSE 0 END)
                   AS special_active
        FROM (""" + HELD_WORKOUTS + """) AS h
        JOIN trainer tr ON tr.trainer_id = h.trainer_id
        GROUP BY tr.trainer_id, tr.full_name, tr.removal_date
        """,
        held_parameters(first_day, last_day, now),
    )
