"""FITTAU website: Flask entry point.

Pages: marketing page, registration, login, waiting for approval, a placeholder
personal page, and the admin approval screen. All SQL is in db.py.
"""

import os
import re
from datetime import date, datetime, timedelta
from functools import wraps
from urllib.parse import urlparse

from flask import Flask, g, redirect, render_template, request, session, url_for
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

import db
from texts.he import TEXTS

app = Flask(__name__)

# Sessions are saved as files on the server. The browser only gets a random session ID.
app.config.update(
    SESSION_TYPE="filesystem",
    SESSION_FILE_DIR=os.path.join(app.root_path, "flask_session_data"),
    SESSION_PERMANENT=True,
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
    SESSION_REFRESH_EACH_REQUEST=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
Session(app)

db.init_app(app)

# Every workout lasts the same time. Used by the schedule pages (later step).
WORKOUT_DURATION_MINUTES = 60

# Display modes. The chosen one is kept in a cookie; light is the default.
THEMES = ["light", "dark", "eran"]
DEFAULT_THEME = "light"
THEME_COOKIE = "fittau_theme"
THEME_COOKIE_MAX_AGE = 60 * 60 * 24 * 365  # one year, in seconds


# ---------------------------------------------------------------------------
# Hero helpers
# ---------------------------------------------------------------------------

# Display order of the workout pills in the hero. It only sorts the names that come
# from db.get_special_workout_types(); a type that is not listed here (for example one an
# admin adds later) still appears, at the end.
HERO_TYPE_ORDER = ["פילאטיס", "יוגה", "קרוספיט", "אגרוף",
                   "אימון רצועות", "אינטרוולים עצימים", "מתיחות וגמישות"]


def order_for_hero(workout_types):
    """Return the workout types sorted for the hero pills (see HERO_TYPE_ORDER)."""
    def position(workout_type):
        name = workout_type["workout_name"]
        return HERO_TYPE_ORDER.index(name) if name in HERO_TYPE_ORDER else len(HERO_TYPE_ORDER)
    return sorted(workout_types, key=position)


# ---------------------------------------------------------------------------
# Logged-in user and permissions
# ---------------------------------------------------------------------------

@app.before_request
def load_user():
    """Read the logged-in user from the database into g.user (None for a guest).

    The session holds only the ID and the role. The name and the approval status
    are read again on every request, so they are always up to date.
    """
    g.user = None
    if request.endpoint == "static" or "user_id" not in session:
        return
    try:
        g.user = db.get_user(session["user_id"])
    except db.DatabaseError as error:
        app.logger.error("Could not load the logged-in user: %s", error)
        return
    if g.user is None:
        session.clear()  # the user no longer exists
    else:
        session["role"] = g.user["role"]


def role_required(role):
    """Decorator: only a logged-in user with this role ("trainee" or "admin") may enter."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if session["role"] != role:
                return render_template("message.html", message=TEXTS["no_access"]), 403
            return view(*args, **kwargs)
        return wrapper
    return decorator


def user_home():
    """Address of the first page for the logged-in user, by role and approval status."""
    user = db.get_user(session["user_id"])
    if user["role"] == "admin":
        return url_for("admin_pending")
    if user["admin_approval_status"] == "APPROVED":
        return url_for("personal")
    return url_for("pending")


@app.errorhandler(db.DatabaseError)
def database_error(error):
    """Friendly page when MySQL fails. The technical error goes to the server log only."""
    app.logger.error("Database error: %s", error)
    return render_template("message.html", message=TEXTS["server_problem"]), 503


# ---------------------------------------------------------------------------
# Registration checks
# ---------------------------------------------------------------------------

# Longest text each database column can hold.
MAX_LENGTHS = {"full_name": 100, "email": 100, "city": 50, "street": 50}


def read_registration_form():
    """The submitted values without extra spaces. Passwords are read separately."""
    names = ["full_name", "id_number", "birth_date", "phone_number",
             "city", "street", "house_number", "email"]
    values = {name: request.form.get(name, "").strip() for name in names}
    values["health_declaration"] = "health_declaration" in request.form
    return values


def is_past_date(text):
    """True for a real date like 1999-12-31 that is before today."""
    try:
        birth_date = datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return False
    return date(1900, 1, 1) <= birth_date < date.today()


def format_phone(text):
    """Return a mobile number as 050-0000000, or None if it is not valid."""
    digits = text.replace("-", "").replace(" ", "")
    if not re.fullmatch(r"05[0-9]{8}", digits):
        return None
    return digits[:3] + "-" + digits[3:]


def validate_registration(values, password, confirm_password):
    """Check the form. Returns a dict of field name -> error message (empty if all is well)."""
    messages = TEXTS["register"]["errors"]
    errors = {}

    # Checks of the format. An empty field gets the "required" message below instead.
    if not re.fullmatch(r"[0-9]{9}", values["id_number"]):
        errors["id_number"] = messages["id_number"]
    if not is_past_date(values["birth_date"]):
        errors["birth_date"] = messages["birth_date"]
    if format_phone(values["phone_number"]) is None:
        errors["phone_number"] = messages["phone_number"]
    if not re.fullmatch(r"[0-9]{1,6}", values["house_number"]) or int(values["house_number"]) == 0:
        errors["house_number"] = messages["house_number"]
    if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+", values["email"]):
        errors["email"] = messages["email"]
    if len(password) < 8:
        errors["password"] = messages["password"]
    if password != confirm_password:
        errors["confirm_password"] = messages["confirm_password"]

    for name, max_length in MAX_LENGTHS.items():
        if len(values[name]) > max_length:
            errors[name] = messages["too_long"].format(count=max_length)

    # Everything is required, except the health declaration.
    all_fields = {**values, "password": password, "confirm_password": confirm_password}
    for name, value in all_fields.items():
        if value == "":
            errors[name] = messages["required"]
    return errors


def find_duplicates(values):
    """Errors for an ID number or an email that is already registered."""
    messages = TEXTS["register"]["errors"]
    errors = {}
    if db.id_exists(values["id_number"]):
        errors["id_number"] = messages["id_exists"]
    if db.email_exists(values["email"]):
        errors["email"] = messages["email_exists"]
    return errors


# ---------------------------------------------------------------------------
# Template helpers
# ---------------------------------------------------------------------------

def current_theme():
    """The display mode from the cookie, or the default if it is missing or invalid."""
    theme = request.cookies.get(THEME_COOKIE)
    return theme if theme in THEMES else DEFAULT_THEME


def is_safe_local_path(target):
    """True only for a path on this site, like '/' or '/page?x=1'.

    Rejects full URLs ('https://other.site'), protocol-relative ones ('//other.site')
    and backslash tricks, so the theme switch cannot redirect to another site.
    """
    if not target or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc


@app.context_processor
def inject_globals():
    """Values every template needs: texts, year, display mode, and the current page path."""
    theme = current_theme()
    next_theme = THEMES[(THEMES.index(theme) + 1) % len(THEMES)]
    # full_path ends with "?" when there is no query string; drop it.
    current_path = request.full_path.rstrip("?") if request else "/"
    user = g.get("user")  # set in load_user
    return {
        "t": TEXTS,
        "current_year": date.today().year,
        "theme": theme,
        "next_theme": next_theme,
        "current_path": current_path,
        "user": user,
        "first_name": user["full_name"].split()[0] if user else "",
    }


@app.template_filter("price")
def format_price(amount):
    """Format a price with a thousands separator and the shekel sign: 2400 -> '2,400 ₪'."""
    return TEXTS["price_format"].format(amount=f"{round(amount):,}")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    """Marketing page: hero, about, special workout types, plan prices, FAQ.

    If MySQL is unavailable, the page still loads: the data sections show a short
    Hebrew message (db_error=True) and the technical error goes to the server log only.
    """
    try:
        workout_types = db.get_special_workout_types()
        plans = db.get_subscription_plans()
    except db.DatabaseError as error:
        app.logger.error("Database unavailable on the home page: %s", error)
        return render_template("index.html", db_error=True,
                               workout_types=[], hero_types=[], plans=[], annual_saving=None)

    # How much the annual plan saves compared with paying monthly for a year.
    prices = {plan["subscription_type"]: plan["price"] for plan in plans}
    annual_saving = None
    if "MONTHLY" in prices and "ANNUAL" in prices:
        annual_saving = prices["MONTHLY"] * 12 - prices["ANNUAL"]

    return render_template(
        "index.html",
        db_error=False,
        workout_types=workout_types,
        hero_types=order_for_hero(workout_types),
        plans=plans,
        annual_saving=annual_saving,
    )


@app.route("/theme", methods=["POST"])
def set_theme():
    """Save the chosen display mode in a cookie and go back to the page the user was on."""
    theme = request.form.get("theme")
    if theme not in THEMES:
        theme = DEFAULT_THEME

    target = request.form.get("next", "")
    if not is_safe_local_path(target):
        target = url_for("home")

    response = redirect(target)
    response.set_cookie(THEME_COOKIE, theme, max_age=THEME_COOKIE_MAX_AGE,
                        samesite="Lax", httponly=True)
    return response


@app.route("/register", methods=["GET", "POST"])
def register():
    """Registration form. A new trainee is saved as PENDING and logged in."""
    if "user_id" in session:
        return redirect(user_home())
    if request.method == "GET":
        return render_template("register.html", values={}, errors={})

    values = read_registration_form()
    password = request.form.get("password", "")
    errors = validate_registration(values, password, request.form.get("confirm_password", ""))
    # A format error stays; the duplicate check adds messages only to valid fields.
    errors = {**find_duplicates(values), **errors}

    if not errors:
        new_user = {**values, "phone_number": format_phone(values["phone_number"])}
        try:
            db.create_trainee(new_user, generate_password_hash(password), date.today())
        except db.DuplicateError:
            # Someone registered the same ID or email a moment ago.
            errors = find_duplicates(values)
            if not errors:
                raise

    if errors:
        # The passwords are not sent back to the page.
        return render_template("register.html", values=values, errors=errors)

    session["user_id"] = values["id_number"]
    session["role"] = "trainee"
    return redirect(url_for("pending"))


@app.route("/login", methods=["GET", "POST"])
def login():
    """One login screen for trainees and admins."""
    if "user_id" in session:
        return redirect(user_home())
    if request.method == "GET":
        return render_template("login.html", email="", error=None)

    email = request.form.get("email", "").strip()
    user = db.get_user_by_email(email)
    # The same message for a wrong email and for a wrong password.
    if user is None or not check_password_hash(user["password"], request.form.get("password", "")):
        return render_template("login.html", email=email, error=TEXTS["login"]["error"])

    session["user_id"] = user["id_number"]
    session["role"] = db.get_user(user["id_number"])["role"]
    return redirect(user_home())


@app.route("/logout")
def logout():
    """Clear the session and go back to the login page."""
    session.clear()
    return redirect(url_for("login"))


@app.route("/pending")
@role_required("trainee")
def pending():
    """Waiting for approval. Once approved, the trainee moves to the personal page."""
    trainee = db.get_user(session["user_id"])
    if trainee["admin_approval_status"] == "APPROVED":
        return redirect(url_for("personal"))
    return render_template("pending.html", plans=db.get_subscription_plans())


@app.route("/my")
@role_required("trainee")
def personal():
    """Placeholder personal page, for approved trainees only."""
    trainee = db.get_user(session["user_id"])
    if trainee["admin_approval_status"] != "APPROVED":
        return redirect(url_for("pending"))
    return render_template("personal.html")


@app.route("/admin/pending")
@role_required("admin")
def admin_pending():
    """The trainees who are waiting for approval."""
    # One-time message from the approve route below.
    message = session.pop("message", None)
    return render_template("admin_pending.html", trainees=db.get_pending_trainees(),
                           message=message)


@app.route("/admin/pending/<trainee_id>/approve", methods=["POST"])
@role_required("admin")
def approve(trainee_id):
    """Approve one trainee and go back to the list with a message."""
    if db.approve_trainee(trainee_id) == 1:
        trainee = db.get_user(trainee_id)
        session["message"] = TEXTS["admin_pending"]["approved"].format(name=trainee["full_name"])
    else:
        session["message"] = TEXTS["admin_pending"]["not_waiting"]
    return redirect(url_for("admin_pending"))


if __name__ == "__main__":
    app.run(debug=True)
