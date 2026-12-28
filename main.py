"""FITTAU website: Flask entry point.

Pages: marketing page, registration, login, waiting for approval, the trainee area
(personal page, health declaration, subscription, schedule, my registrations) and the
admin approval screen. All SQL is in db.py, and the studio's rules are in rules.py.
"""

import os
import re
from datetime import date, datetime, timedelta
from functools import wraps
from urllib.parse import urlparse

from flask import Flask, abort, g, redirect, render_template, request, session, url_for
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

import db
import rules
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


def approved_required(view):
    """Decorator for the trainee area. A trainee who is still pending goes to /pending."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        g.trainee = db.get_trainee(session["user_id"], rules.get_now().date())
        g.state = rules.subscription_state(g.trainee)
        if g.state == "pending":
            return redirect(url_for("pending"))
        return view(*args, **kwargs)
    return role_required("trainee")(wrapper)


def subscription_required(view):
    """Decorator: only a valid subscription may enter. Others see the locked page."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.state != "valid":
            if request.method == "POST":
                return redirect(url_for("schedule"))
            return render_template("locked.html", state=g.state)
        return view(*args, **kwargs)
    return approved_required(wrapper)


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


@app.errorhandler(404)
def not_found(error):
    """Friendly page for an address that does not exist."""
    return render_template("message.html", message=TEXTS["not_found"]), 404


# ---------------------------------------------------------------------------
# One-time messages
# ---------------------------------------------------------------------------

def set_message(message, **values):
    """Keep a message (title and one line) for the next page."""
    session["message"] = {"title": message["title"].format(**values),
                          "text": message["text"].format(**values)}


def pop_message():
    """The waiting message, or None. base.html calls it, so it is shown only once."""
    return session.pop("message", None)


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
    return date(1900, 1, 1) <= birth_date < rules.get_now().date()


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

    Rejects full URLs ('https://other.site'), protocol-relative ones ('//other.site'),
    backslashes and hidden characters such as a tab, so the theme control cannot
    redirect to another site.
    """
    if not target.startswith("/") or target.startswith("//"):
        return False
    if "\\" in target or not target.isprintable():
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc


@app.context_processor
def inject_globals():
    """Values every template needs: texts, display mode, current page and user."""
    # full_path ends with "?" when there is no query string; drop it.
    current_path = request.full_path.rstrip("?") if request else "/"
    user = g.get("user")  # set in load_user
    return {
        "t": TEXTS,
        "current_year": rules.get_now().year,
        "theme": current_theme(),
        "themes": THEMES,
        "current_path": current_path,
        "user": user,
        "first_name": user["full_name"].split()[0] if user else "",
        # Approved trainees get their own links in the top bar.
        "trainee_nav": bool(user) and user["admin_approval_status"] == "APPROVED",
        "active_link": NAV_LINKS.get(request.endpoint) if request else None,
        "pop_message": pop_message,
        "rules": rules,
    }


# Which top bar link is marked on each trainee page.
NAV_LINKS = {
    "personal": "personal",
    "schedule": "schedule",
    "register_workout": "schedule",
    "my_registrations": "my_registrations",
    "cancel_workout": "my_registrations",
    "subscription": "subscription",
    "buy": "subscription",
    "health": "subscription",
}


@app.template_filter("price")
def format_price(amount):
    """Format a price with a thousands separator and the shekel sign: 2400 -> '2,400 ₪'."""
    return TEXTS["price_format"].format(amount=f"{round(amount):,}")


@app.template_filter("full_date")
def format_full_date(day):
    """31.12.2026"""
    return day.strftime("%d.%m.%Y")


@app.template_filter("short_date")
def format_short_date(day):
    """31.12"""
    return day.strftime("%d.%m")


@app.template_filter("weekday")
def format_weekday(day):
    """The Hebrew name of the day: 'ראשון'."""
    return TEXTS["weekdays"][(day.weekday() + 1) % 7]


@app.template_filter("hours")
def format_hours(workout):
    """18:00–19:00. The two invisible marks keep it left to right inside Hebrew text."""
    return f"\u2066{workout['start']:%H:%M}–{workout['end']:%H:%M}\u2069"


@app.template_filter("workout_name")
def format_workout_name(workout):
    """The name of a special workout, or 'אימון רגיל'."""
    return workout["workout_name"] or TEXTS["workout"]["regular_name"]


@app.template_filter("when")
def format_when(workout):
    """'היום ב-19:00', 'מחר ב-19:00' or 'ביום שלישי, 05.01, ב-19:00'."""
    days = (workout["workout_date"] - rules.get_now().date()).days
    texts = TEXTS["workout"]
    text = texts["today"] if days == 0 else texts["tomorrow"] if days == 1 else texts["on_day"]
    return text.format(time=f"{workout['start']:%H:%M}",
                       weekday=format_weekday(workout["workout_date"]),
                       date=format_short_date(workout["workout_date"]))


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
            db.create_trainee(new_user, generate_password_hash(password),
                              rules.get_now().date())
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


# ---------------------------------------------------------------------------
# Trainee area: personal page, health declaration, subscription
# ---------------------------------------------------------------------------

def greeting(now):
    """The greeting for this hour. The last one in the list covers the night."""
    for item in TEXTS["personal"]["greetings"]:
        if item["from"] <= now.hour < item["to"]:
            return item
    return TEXTS["personal"]["greetings"][-1]


@app.route("/my")
@approved_required
def personal():
    """Personal page: greeting, notices, next workout, quotas and nearest workouts."""
    now = rules.get_now()
    page = {
        "greeting": greeting(now),
        "trainee": g.trainee,
        "state": g.state,
        "ending_soon": rules.is_ending_soon(g.trainee, now.date()),
    }
    if g.state != "valid":
        return render_template("personal.html", **page)

    registrations = db.get_registrations(session["user_id"])
    upcoming = [r for r in registrations if rules.history_state(r, now) == "upcoming"]

    # The three nearest workouts this trainee can register for, with their state.
    suggestions = []
    for workout in db.get_workouts(session["user_id"], now,
                                   now + timedelta(days=rules.DAYS_AHEAD)):
        workout["state"] = rules.row_state(workout, registrations)
        if workout["state"] in rules.CAN_REGISTER and len(suggestions) < 3:
            suggestions.append(workout)

    return render_template("personal.html", **page, upcoming=upcoming,
                           quotas=rules.quotas(registrations, now.date()),
                           suggestions=suggestions)


@app.route("/health", methods=["GET", "POST"])
@approved_required
def health():
    """Sign the health declaration. It cannot be undone."""
    if g.trainee["health_declaration"]:
        return redirect(url_for("subscription"))
    if request.method == "GET":
        return render_template("health.html", error=None)
    if "health_declaration" not in request.form:
        return render_template("health.html", error=TEXTS["health"]["required"])
    db.sign_health_declaration(session["user_id"])
    set_message(TEXTS["messages"]["health_signed"])
    return redirect(url_for("personal"))


def add_dates(plan):
    """Add the start and end dates that a purchase made today would get."""
    plan["start"], plan["end"] = rules.purchase_dates(
        g.trainee["last_end_date"], rules.get_now().date(), plan["duration_months"])
    return plan


@app.route("/subscription")
@approved_required
def subscription():
    """Subscription status, the two plans, and the purchase history."""
    plans = [add_dates(plan) for plan in db.get_subscription_plans()]
    prices = {plan["subscription_type"]: plan["price"] for plan in plans}
    saving = 0
    if "MONTHLY" in prices and "ANNUAL" in prices:
        saving = prices["MONTHLY"] * 12 - prices["ANNUAL"]
    last_end = g.trainee["last_end_date"]
    days_left = (last_end - rules.get_now().date()).days if last_end else -1
    return render_template("subscription.html", trainee=g.trainee, state=g.state,
                           plans=plans, saving=saving, days_left=days_left,
                           purchases=db.get_purchases(session["user_id"]))


@app.route("/subscription/buy/<subscription_type>", methods=["GET", "POST"])
@approved_required
def buy(subscription_type):
    """Confirmation page of a purchase (GET), and the purchase itself (POST)."""
    plan = db.get_plan(subscription_type)
    if plan is None:
        abort(404)
    add_dates(plan)
    if request.method == "GET":
        return render_template("buy.html", plan=plan, trainee=g.trainee)

    result = db.buy_subscription(session["user_id"], plan["subscription_type"],
                                 request.form.get("shown_price", ""),
                                 request.form.get("shown_start", ""),
                                 rules.get_now().date())
    if result == "changed":
        set_message(TEXTS["messages"]["purchase_changed"])
        return redirect(url_for("buy", subscription_type=plan["subscription_type"]))
    if result == "bought":
        name = "bought" if g.trainee["health_declaration"] else "bought_no_health"
        set_message(TEXTS["messages"][name], start=format_full_date(plan["start"]),
                    end=format_full_date(plan["end"]))
    return redirect(url_for("subscription"))


# ---------------------------------------------------------------------------
# Trainee area: schedule and registrations (a valid subscription is required)
# ---------------------------------------------------------------------------

# The values each schedule filter may have. Type and trainer come from the data.
FILTER_VALUES = {
    "kind": ["REGULAR", "SPECIAL"],
    "difficulty": ["1", "2", "3", "4", "5"],
    "hours": ["morning", "noon", "evening"],
    "free": ["1"],
}


def read_filters():
    """The schedule filters from the address. An unknown value is ignored."""
    filters = {"type": request.args.get("type", ""),
               "trainer": request.args.get("trainer", "")}
    for name, allowed in FILTER_VALUES.items():
        value = request.args.get(name, "")
        filters[name] = value if value in allowed else ""
    return filters


def read_day(first_day, last_day):
    """The chosen day from the address, kept inside the registration window."""
    try:
        day = date.fromisoformat(request.args.get("day", ""))
    except ValueError:
        return first_day
    return min(max(day, first_day), last_day)


@app.route("/schedule")
@subscription_required
def schedule():
    """The workouts of one day, inside the next 14 days."""
    now = rules.get_now()
    until = now + timedelta(days=rules.DAYS_AHEAD)
    today, last_day = now.date(), until.date()
    day = read_day(today, last_day)
    filters = read_filters()

    window = db.get_workouts(session["user_id"], now, until)
    registrations = db.get_registrations(session["user_id"])
    day_workouts = [w for w in window if w["workout_date"] == day]
    workouts = [w for w in day_workouts if rules.matches_filters(w, filters)]
    for workout in workouts:
        workout["state"] = rules.row_state(workout, registrations)

    # The strip: seven days from Sunday, with a dot where there is an active registration.
    my_days = {r["workout_date"] for r in registrations if r["my_status"] == "ACTIVE"}
    sunday = rules.week_start(day)
    week = []
    for i in range(7):
        week_day = sunday + timedelta(days=i)
        week.append({"date": week_day, "open": today <= week_day <= last_day,
                     "dot": week_day in my_days})
    previous_day = max(sunday - timedelta(days=7), today) if sunday > today else None
    next_day = sunday + timedelta(days=7)

    def link(**changes):
        """Address of the schedule with the same day and filters, except the changes."""
        values = {**filters, "day": day.isoformat(), **changes}
        return url_for("schedule", **{k: v for k, v in values.items() if v})

    return render_template("schedule.html", day=day, week=week, workouts=workouts,
                           day_is_empty=not day_workouts, filters=filters, link=link,
                           previous_day=previous_day,
                           next_day=next_day if next_day <= last_day else None,
                           quotas=rules.quotas(registrations, day),
                           types=db.get_special_workout_types(),
                           trainers=sorted({w["trainer_name"] for w in window}))


@app.route("/schedule/<int:workout_number>/register", methods=["GET", "POST"])
@subscription_required
def register_workout(workout_number):
    """Confirmation page of a registration (GET), and the registration itself (POST)."""
    now = rules.get_now()
    workout = db.get_workout(session["user_id"], workout_number)
    if workout is None:
        abort(404)
    back_to_day = url_for("schedule", day=workout["workout_date"].isoformat())

    if request.method == "GET":
        registrations = db.get_registrations(session["user_id"])
        problem = rules.registration_problem(g.trainee, workout, registrations, now)
        if problem:
            set_message(TEXTS["messages"][problem])
            return redirect(back_to_day)
        return render_template(
            "register_workout.html", workout=workout,
            cost=rules.workout_cost(workout, registrations), back_to_day=back_to_day,
            quotas=rules.quotas(registrations, workout["workout_date"]),
            after_subscription=workout["workout_date"] > g.trainee["last_end_date"])

    # Everything is checked again inside the transaction.
    result = db.register_for_workout(session["user_id"], workout_number,
                                     request.form.get("shown_cost", ""), now)
    if result == "price_changed":
        set_message(TEXTS["messages"]["price_changed"])
        return redirect(url_for("register_workout", workout_number=workout_number))
    if result != "registered":
        set_message(TEXTS["messages"][result])
        return redirect(back_to_day)
    set_message(TEXTS["messages"]["registered"], name=format_workout_name(workout),
                weekday=format_weekday(workout["workout_date"]),
                date=format_short_date(workout["workout_date"]), hours=format_hours(workout))
    return redirect(url_for("my_registrations"))


@app.route("/my-registrations")
@subscription_required
def my_registrations():
    """Two tabs: upcoming registrations, and history (also canceled ones)."""
    now = rules.get_now()
    upcoming, history = [], []
    for registration in db.get_registrations(session["user_id"]):
        registration["state"] = rules.history_state(registration, now)
        (upcoming if registration["state"] == "upcoming" else history).append(registration)
    history.reverse()  # the newest first
    tab = "history" if request.args.get("tab") == "history" else "upcoming"
    return render_template("my_registrations.html", tab=tab, upcoming_count=len(upcoming),
                           rows=history if tab == "history" else upcoming)


@app.route("/my-registrations/<int:workout_number>/cancel", methods=["GET", "POST"])
@subscription_required
def cancel_workout(workout_number):
    """Confirmation page of a cancellation (GET), and the cancellation itself (POST)."""
    now = rules.get_now()
    workout = db.get_workout(session["user_id"], workout_number)
    # my_status is empty for a workout that only someone else registered for.
    if workout is None or workout["my_status"] is None:
        abort(404)

    if request.method == "POST":
        result = db.cancel_registration(session["user_id"], workout_number, now)
        if result == "canceled" and workout["my_amount"] > 0:
            result = "canceled_paid"
    elif workout["my_status"] != "ACTIVE":
        result = "not_active"
    elif workout["start"] <= now:
        result = "started_cancel"
    else:
        return render_template("cancel_workout.html", workout=workout)

    set_message(TEXTS["messages"][result])
    return redirect(url_for("my_registrations"))


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------

@app.route("/admin/pending")
@role_required("admin")
def admin_pending():
    """The trainees who are waiting for approval."""
    return render_template("admin_pending.html", trainees=db.get_pending_trainees())


@app.route("/admin/pending/<trainee_id>/approve", methods=["POST"])
@role_required("admin")
def approve(trainee_id):
    """Approve one trainee and go back to the list with a message."""
    if db.approve_trainee(trainee_id) == 1:
        trainee = db.get_user(trainee_id)
        set_message(TEXTS["admin_pending"]["approved"], name=trainee["full_name"])
    else:
        set_message(TEXTS["admin_pending"]["not_waiting"])
    return redirect(url_for("admin_pending"))


if __name__ == "__main__":
    app.run(debug=True)
