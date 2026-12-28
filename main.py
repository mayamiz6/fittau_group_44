"""FITTAU website: Flask entry point.

Pages: marketing page, registration, login, waiting for approval, the trainee area
(personal page, health declaration, subscription, schedule, my registrations) and the
admin area (home, schedule, trainers, types, prices, trainees, approvals). All SQL is in db.py, and the studio's rules are in rules.py.
"""

import os
import re
from datetime import date, datetime, timedelta
from decimal import Decimal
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


def admin_required(view):
    """Decorator for every admin page and action. Also counts the pending, for the menu."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        g.pending_count = db.count_pending()
        return view(*args, **kwargs)
    return role_required("admin")(wrapper)


def user_home():
    """Address of the first page for the logged-in user, by role and approval status."""
    user = db.get_user(session["user_id"])
    if user["role"] == "admin":
        return url_for("admin_home")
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
        "pending_count": g.get("pending_count", 0),
        "pop_message": pop_message,
        "rules": rules,
    }


# Which menu link is marked on each page.
NAV_LINKS = {
    "personal": "personal",
    "schedule": "schedule",
    "register_workout": "schedule",
    "my_registrations": "my_registrations",
    "cancel_workout": "my_registrations",
    "subscription": "subscription",
    "buy": "subscription",
    "health": "subscription",
    # Admin side menu.
    "admin_home": "home",
    "admin_schedule": "schedule",
    "admin_schedule_new": "schedule",
    "admin_workout": "schedule",
    "admin_replace_trainer": "schedule",
    "admin_change_type": "schedule",
    "admin_pending": "pending",
    "admin_trainees": "trainees",
    "admin_trainee": "trainees",
    "admin_reports": "reports",
    "admin_report_slots": "reports",
    "admin_report_ages": "reports",
    "admin_report_trainers": "reports",
    "admin_trainers": "trainers",
    "admin_trainer_new": "trainers",
    "admin_trainer": "trainers",
    "admin_trainer_remove": "trainers",
    "admin_types": "types",
    "admin_type_new": "types",
    "admin_type": "types",
    "admin_plans": "plans",
    "admin_plan_price": "plans",
}


@app.template_filter("price")
def format_price(amount):
    """Format a price with a thousands separator and the shekel sign: 2400 -> '2,400 ₪'."""
    # Agorot are shown only when there are any: 50 -> '50 ₪', 49.90 -> '49.90 ₪'.
    amount = round(amount, 2)
    text = f"{amount:,.0f}" if amount == int(amount) else f"{amount:,.2f}"
    return TEXTS["price_format"].format(amount=text)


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


@app.template_filter("clock")
def format_clock(start_time):
    """A MySQL TIME (a timedelta since midnight) as '07:00'."""
    return f"{datetime.min + start_time:%H:%M}"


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


def split_registrations(trainee_id, now):
    """All registrations of a trainee as two lists: upcoming (nearest first), and history
    (newest first, also canceled ones)."""
    upcoming, history = [], []
    for registration in db.get_registrations(trainee_id):
        registration["state"] = rules.history_state(registration, now)
        (upcoming if registration["state"] == "upcoming" else history).append(registration)
    history.reverse()
    return upcoming, history


@app.route("/my-registrations")
@subscription_required
def my_registrations():
    """Two tabs: upcoming registrations, and history (also canceled ones)."""
    upcoming, history = split_registrations(session["user_id"], rules.get_now())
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
# Admin: home, trainees and approvals
# ---------------------------------------------------------------------------

def studio_numbers(first_day, last_day, now):
    """The numbers of the admin home and of the reports overview.

    Both pages use this one calculation, so they can never disagree.
    """
    states = [rules.subscription_state(t) for t in db.get_approved_trainees(now.date())]
    numbers = db.get_held_totals(first_day, last_day, now)
    numbers["active_count"] = states.count("valid")
    numbers["inactive_count"] = len(states) - states.count("valid")
    numbers["subscription_income"] = db.get_subscription_income(first_day, last_day)
    numbers["income"] = numbers["subscription_income"] + numbers["special_paid"]
    numbers["occupancy"] = rules.percent(numbers["active"], numbers["places"])
    numbers["canceled_share"] = rules.percent(numbers["canceled"],
                                              numbers["active"] + numbers["canceled"])
    return numbers


@app.route("/admin")
@admin_required
def admin_home():
    """Numbers of this month, today's workouts, the schedule status and the trainers."""
    now = rules.get_now()
    today = now.date()
    first_day = today.replace(day=1)
    slots, taken = db.get_fixed_slots(), db.get_taken_slots(today)
    next_sunday = rules.week_start(today) + timedelta(days=7)

    return render_template(
        "admin_home.html",
        now=now,
        numbers=studio_numbers(first_day, today, now),
        month_dates={"from": first_day.isoformat(), "to": today.isoformat()},
        today_workouts=db.get_workouts_by_date(today, today),
        scheduled_until=rules.scheduled_until(slots, taken, now),
        free_week=rules.first_free_week(slots, taken, now),
        next_sunday=next_sunday,
        next_week_free=len(rules.free_slots(slots, taken, next_sunday, now)),
        trainers=[t for t in db.get_trainers(now) if t["removal_date"] is None],
    )


@app.route("/admin/pending")
@admin_required
def admin_pending():
    """The trainees who are waiting for approval."""
    return render_template("admin_pending.html", trainees=db.get_pending_trainees())


@app.route("/admin/pending/<trainee_id>/approve", methods=["POST"])
@admin_required
def approve(trainee_id):
    """Approve one trainee and go back to the list with a message."""
    if db.approve_trainee(trainee_id) == 1:
        trainee = db.get_user(trainee_id)
        set_message(TEXTS["admin_pending"]["approved"], name=trainee["full_name"])
    else:
        set_message(TEXTS["admin_pending"]["not_waiting"])
    return redirect(url_for("admin_pending"))


TRAINEE_TABS = ["all", "active", "inactive", "new"]
TRAINEES_PER_PAGE = 15


@app.route("/admin/trainees")
@admin_required
def admin_trainees():
    """Approved trainees: tabs with counts, search by name, 15 in a page."""
    today = rules.get_now().date()
    search = request.args.get("search", "").strip()
    tab = request.args.get("tab", "all")
    if tab not in TRAINEE_TABS:
        tab = "all"

    found = [t for t in db.get_approved_trainees(today)
             if search.lower() in t["full_name"].lower()]
    for trainee in found:
        trainee["state"] = rules.subscription_state(trainee)
    counts = {name: sum(rules.in_trainee_tab(t, name, today) for t in found)
              for name in TRAINEE_TABS}
    rows = [t for t in found if rules.in_trainee_tab(t, tab, today)]

    pages = max(1, (len(rows) + TRAINEES_PER_PAGE - 1) // TRAINEES_PER_PAGE)
    page = min(max(request.args.get("page", 1, type=int), 1), pages)
    first = (page - 1) * TRAINEES_PER_PAGE
    return render_template("admin_trainees.html", tab=tab, search=search, counts=counts,
                           page=page, pages=pages,
                           trainees=rows[first:first + TRAINEES_PER_PAGE])


@app.route("/admin/trainees/<trainee_id>")
@admin_required
def admin_trainee(trainee_id):
    """Everything about one approved trainee. View only."""
    now = rules.get_now()
    trainee = db.get_trainee(trainee_id, now.date())
    if trainee is None or trainee["admin_approval_status"] != "APPROVED":
        abort(404)
    upcoming, history = split_registrations(trainee_id, now)
    tab = "history" if request.args.get("tab") == "history" else "upcoming"
    return render_template("admin_trainee.html", trainee=trainee, tab=tab,
                           state=rules.subscription_state(trainee),
                           purchases=db.get_purchases(trainee_id),
                           upcoming_count=len(upcoming), history_count=len(history),
                           rows=history if tab == "history" else upcoming)


# ---------------------------------------------------------------------------
# Admin: weekly schedule and workouts
# ---------------------------------------------------------------------------

def read_date(name):
    """A date from the address or the form, or None. Only years that make sense."""
    try:
        day = date.fromisoformat(request.values.get(name, ""))
    except ValueError:
        return None
    return day if 2000 <= day.year <= 2100 else None


def show_week(day):
    """Redirect to the week of this day in the admin schedule."""
    return redirect(url_for("admin_schedule", week=rules.week_start(day).isoformat()))


@app.route("/admin/schedule")
@admin_required
def admin_schedule():
    """One week: every fixed slot, with its workout or a link to schedule one."""
    now = rules.get_now()
    sunday = rules.week_start(read_date("week") or now.date())
    saturday = sunday + timedelta(days=6)
    return render_template(
        "admin_schedule.html", now=now, sunday=sunday, saturday=saturday,
        week=rules.build_week(db.get_fixed_slots(), db.get_workouts_by_date(sunday, saturday),
                              sunday, now),
        previous_week=sunday - timedelta(days=7), next_week=sunday + timedelta(days=7))


def find_slot(day, start_text, slot_type):
    """The fixed slot of this date and time, with its start. (None, None) if there is none."""
    for slot in db.get_fixed_slots():
        start = rules.slot_start(slot, rules.week_start(day))
        if (start.date() == day and f"{start:%H:%M}" == start_text
                and slot["slot_type"] == slot_type):
            return slot, start
    return None, None


def find_type(types):
    """The type chosen in the address or the form, if it is one of these types."""
    for special_type in types:
        if str(special_type["special_workout_type_number"]) == request.values.get("type"):
            return special_type
    return None


@app.route("/admin/schedule/new", methods=["GET", "POST"])
@admin_required
def admin_schedule_new():
    """Schedule a workout in a free slot. The day, time and slot type cannot be changed."""
    now = rules.get_now()
    day = read_date("date")
    slot, start = None, None
    if day:
        slot, start = find_slot(day, request.values.get("time"), request.values.get("slot_type"))
    if slot is None:
        abort(404)
    if start <= now:
        set_message(TEXTS["messages"]["slot_passed"])
        return show_week(day)

    # A special workout needs a type first. chosen_type stays None for a regular one.
    is_special = slot["slot_type"] == "SPECIAL"
    types = db.get_types_with_trainers() if is_special else []
    chosen_type = find_type(types)
    type_number = chosen_type["special_workout_type_number"] if chosen_type else None

    if request.method == "POST":
        result = "bad_trainer"
        if chosen_type or not is_special:
            try:
                result = db.schedule_workout(slot, start, type_number,
                                             request.form.get("trainer_id", ""),
                                             session["user_id"])
            except db.DuplicateError:
                result = "taken"  # another admin saved the same slot a moment ago
        set_message(TEXTS["messages"][result])
        if result == "bad_trainer":
            return redirect(url_for("admin_schedule_new", date=day.isoformat(),
                                    time=f"{start:%H:%M}", slot_type=slot["slot_type"],
                                    type=type_number))
        return show_week(day)

    if (start, slot["slot_type"]) in db.get_taken_slots(day):
        set_message(TEXTS["messages"]["taken"])
        return show_week(day)
    show_trainers = chosen_type is not None or not is_special
    return render_template(
        "admin_schedule_new.html", start=start, slot=slot, types=types,
        chosen_type=chosen_type, is_special=is_special, show_trainers=show_trainers,
        trainers=db.get_available_trainers(type_number) if show_trainers else [])


def find_workout(workout_number):
    """A workout for the admin pages, or the 404 page."""
    workout = db.get_workout(None, workout_number)
    if workout is None:
        abort(404)
    return workout


def show_workout(workout_number, result):
    """Redirect to the details of a workout, with a message."""
    set_message(TEXTS["messages"][result])
    return redirect(url_for("admin_workout", workout_number=workout_number))


@app.route("/admin/workouts/<int:workout_number>")
@admin_required
def admin_workout(workout_number):
    """Details of one workout and everyone who registered for it."""
    now = rules.get_now()
    workout = find_workout(workout_number)
    return render_template("admin_workout.html", workout=workout, now=now,
                           started=workout["start"] <= now,
                           staff=db.get_workout_staff(workout_number),
                           participants=db.get_participants(workout_number))


@app.route("/admin/workouts/<int:workout_number>/trainer", methods=["GET", "POST"])
@admin_required
def admin_replace_trainer(workout_number):
    """Choose another trainer for a workout that has not started."""
    now = rules.get_now()
    workout = find_workout(workout_number)
    if workout["start"] <= now:
        return show_workout(workout_number, "workout_started")
    if request.method == "POST":
        result = db.replace_trainer(workout_number, request.form.get("trainer_id", ""),
                                    session["user_id"], now)
        if result == "bad_trainer":
            set_message(TEXTS["messages"][result])
            return redirect(url_for("admin_replace_trainer", workout_number=workout_number))
        return show_workout(workout_number, result)

    current = db.get_workout_staff(workout_number)["trainer_id"]
    others = [t for t in db.get_available_trainers(workout["type_number"])
              if t["trainer_id"] != current]
    return render_template("admin_replace_trainer.html", workout=workout, trainers=others)


@app.route("/admin/workouts/<int:workout_number>/type", methods=["GET", "POST"])
@admin_required
def admin_change_type(workout_number):
    """Change the special type, together with the trainer. Only without active registrations."""
    now = rules.get_now()
    workout = find_workout(workout_number)
    if workout["slot_type"] != "SPECIAL":
        abort(404)
    if workout["start"] <= now:
        return show_workout(workout_number, "workout_started")
    if workout["registered"] > 0:
        return show_workout(workout_number, "has_active")

    types = [t for t in db.get_types_with_trainers()
             if t["special_workout_type_number"] != workout["type_number"]]
    chosen_type = find_type(types)
    type_number = chosen_type["special_workout_type_number"] if chosen_type else None
    if request.method == "POST":
        result = "bad_trainer"
        if chosen_type:
            result = db.change_workout_type(workout_number, type_number,
                                            request.form.get("trainer_id", ""),
                                            session["user_id"], now)
        if result == "bad_trainer":
            set_message(TEXTS["messages"][result])
            return redirect(url_for("admin_change_type", workout_number=workout_number,
                                    type=type_number))
        return show_workout(workout_number, result)
    return render_template(
        "admin_change_type.html", workout=workout, types=types, chosen_type=chosen_type,
        current_trainer=db.get_workout_staff(workout_number)["trainer_id"],
        trainers=db.get_available_trainers(type_number) if chosen_type else [])


# ---------------------------------------------------------------------------
# Admin: trainers
# ---------------------------------------------------------------------------

def read_trainer_form():
    """The submitted trainer details, and the numbers of the checked types that exist."""
    values = {name: request.form.get(name, "").strip()
              for name in ["trainer_id", "full_name", "phone_number", "birth_date"]}
    checked = request.form.getlist("types")
    numbers = {t["special_workout_type_number"] for t in db.get_special_workout_types()
               if str(t["special_workout_type_number"]) in checked}
    return values, numbers


def validate_trainer(values):
    """Errors for the details that can be edited: name, phone and birth date."""
    messages = TEXTS["register"]["errors"]
    errors = {}
    if len(values["full_name"]) > MAX_LENGTHS["full_name"]:
        errors["full_name"] = messages["too_long"].format(count=MAX_LENGTHS["full_name"])
    if format_phone(values["phone_number"]) is None:
        errors["phone_number"] = messages["phone_number"]
    if not is_past_date(values["birth_date"]):
        errors["birth_date"] = messages["birth_date"]
    for name in ["full_name", "phone_number", "birth_date"]:
        if values[name] == "":
            errors[name] = messages["required"]
    return errors


@app.route("/admin/trainers")
@admin_required
def admin_trainers():
    """Two tabs: active trainers, and removed ones."""
    trainers = db.get_trainers(rules.get_now())
    active = [t for t in trainers if t["removal_date"] is None]
    removed = [t for t in trainers if t["removal_date"] is not None]
    tab = "removed" if request.args.get("tab") == "removed" else "active"
    return render_template("admin_trainers.html", tab=tab, active_count=len(active),
                           removed_count=len(removed),
                           trainers=removed if tab == "removed" else active)


@app.route("/admin/trainers/new", methods=["GET", "POST"])
@admin_required
def admin_trainer_new():
    """Add a trainer with certifications."""
    values, numbers, errors = {}, set(), {}
    if request.method == "POST":
        values, numbers = read_trainer_form()
        errors = validate_trainer(values)
        if not re.fullmatch(r"[0-9]{9}", values["trainer_id"]):
            errors["trainer_id"] = TEXTS["register"]["errors"]["id_number"]
        elif db.get_trainer(values["trainer_id"]):
            errors["trainer_id"] = TEXTS["admin_trainer"]["id_exists"]
        if not errors:
            trainer = {**values, "phone_number": format_phone(values["phone_number"])}
            try:
                db.create_trainer(trainer, numbers)
                set_message(TEXTS["messages"]["trainer_added"], name=values["full_name"])
                return redirect(url_for("admin_trainers"))
            except db.DuplicateError:
                errors["trainer_id"] = TEXTS["admin_trainer"]["id_exists"]
    return render_template("admin_trainer.html", trainer=None, values=values, errors=errors,
                           certified=numbers, locked={},
                           types=db.get_special_workout_types())


@app.route("/admin/trainers/<trainer_id>", methods=["GET", "POST"])
@admin_required
def admin_trainer(trainer_id):
    """Edit a trainer. A removed trainer is view only."""
    now = rules.get_now()
    trainer = db.get_trainer(trainer_id)
    if trainer is None:
        abort(404)
    values = {**trainer, "birth_date": trainer["birth_date"].isoformat()}
    held = db.get_certifications(trainer_id)
    certified, errors = held, {}

    if request.method == "POST" and trainer["removal_date"] is None:
        values, certified = read_trainer_form()
        errors = validate_trainer(values)
        if not errors:
            details = {**values, "trainer_id": trainer_id,
                       "phone_number": format_phone(values["phone_number"])}
            result = db.update_trainer(details, certified, now)
            set_message(TEXTS["messages"]["trainer_" + result])
            if result == "saved":
                return redirect(url_for("admin_trainers"))
            return redirect(url_for("admin_trainer", trainer_id=trainer_id))

    # Certifications that cannot be removed now: type number -> its future workouts.
    locked = {}
    for workout in db.get_future_workouts(trainer_id, now):
        if workout["type_number"] in held:
            locked.setdefault(workout["type_number"], []).append(workout)
    return render_template("admin_trainer.html", trainer=trainer, values=values,
                           errors=errors, certified=certified, locked=locked,
                           types=db.get_special_workout_types())


@app.route("/admin/trainers/<trainer_id>/remove", methods=["GET", "POST"])
@admin_required
def admin_trainer_remove(trainer_id):
    """Confirmation page (GET), and marking the trainer as removed (POST)."""
    now = rules.get_now()
    trainer = db.get_trainer(trainer_id)
    if trainer is None:
        abort(404)
    if trainer["removal_date"] is not None:
        return redirect(url_for("admin_trainer", trainer_id=trainer_id))
    if request.method == "POST":
        db.remove_trainer(trainer_id, now.date())
        set_message(TEXTS["messages"]["trainer_was_removed"], name=trainer["full_name"])
        return redirect(url_for("admin_trainers", tab="removed"))
    return render_template("admin_trainer_remove.html", trainer=trainer,
                           workouts=db.get_future_workouts(trainer_id, now))


# ---------------------------------------------------------------------------
# Admin: special types and plan prices
# ---------------------------------------------------------------------------

def read_price(text):
    """A price above 0 with up to two decimals, or None."""
    text = text.strip()
    if not re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,2})?", text) or Decimal(text) == 0:
        return None
    return Decimal(text)


def read_whole_number(text, low, high):
    """A whole number between low and high, or None."""
    text = text.strip()
    if not re.fullmatch(r"[0-9]{1,3}", text) or not low <= int(text) <= high:
        return None
    return int(text)


@app.route("/admin/types")
@admin_required
def admin_types():
    """All special types."""
    return render_template("admin_types.html", types=db.get_special_workout_types())


def save_type_form(type_number):
    """Check and save the type form (type_number is None for a new type). Returns errors."""
    messages = TEXTS["admin_type"]["errors"]
    name = request.form.get("workout_name", "").strip()
    difficulty = read_whole_number(request.form.get("difficulty_level", ""), 1, 5)
    places = read_whole_number(request.form.get("max_participants", ""), 1, 20)
    price = read_price(request.form.get("registration_fee", ""))

    errors = {}
    if not name:
        errors["workout_name"] = TEXTS["register"]["errors"]["required"]
    elif len(name) > 50:
        errors["workout_name"] = TEXTS["register"]["errors"]["too_long"].format(count=50)
    if difficulty is None:
        errors["difficulty_level"] = messages["difficulty_level"]
    if places is None:
        errors["max_participants"] = messages["max_participants"]
    if price is None:
        errors["registration_fee"] = messages["price"]
    if errors:
        return errors

    try:
        if type_number is None:
            db.create_special_type(name, difficulty, places, price)
        else:
            lowest = db.update_special_type(type_number, name, difficulty, places, price,
                                            rules.get_now())
            if lowest:
                errors["max_participants"] = messages["too_low"].format(count=lowest)
    except db.DuplicateError:
        errors["workout_name"] = messages["name_exists"]
    return errors


@app.route("/admin/types/new", methods=["GET", "POST"])
@admin_required
def admin_type_new():
    """Add a special type."""
    errors = {}
    if request.method == "POST":
        errors = save_type_form(None)
        if not errors:
            set_message(TEXTS["messages"]["type_added"])
            return redirect(url_for("admin_types"))
    return render_template("admin_type.html", special_type=None, values=request.form,
                           errors=errors)


@app.route("/admin/types/<int:type_number>", methods=["GET", "POST"])
@admin_required
def admin_type(type_number):
    """Edit a special type. A new price is only for new registrations."""
    special_type = db.get_special_type(type_number)
    if special_type is None:
        abort(404)
    values, errors = special_type, {}
    if request.method == "POST":
        values, errors = request.form, save_type_form(type_number)
        if not errors:
            set_message(TEXTS["messages"]["type_saved"])
            return redirect(url_for("admin_types"))
    return render_template("admin_type.html", special_type=special_type, values=values,
                           errors=errors)


@app.route("/admin/plans")
@admin_required
def admin_plans():
    """The plans. Only the price can be changed."""
    return render_template("admin_plans.html", plans=db.get_subscription_plans(),
                           error_plan=None, value="")


@app.route("/admin/plans/<subscription_type>", methods=["GET", "POST"])
@admin_required
def admin_plan_price(subscription_type):
    """Save a new price for one plan."""
    plan = db.get_plan(subscription_type)
    if plan is None:
        abort(404)
    if request.method == "GET":  # for example, after changing the theme on an error page
        return redirect(url_for("admin_plans"))
    value = request.form.get("price", "")
    price = read_price(value)
    if price is None:
        return render_template("admin_plans.html", plans=db.get_subscription_plans(),
                               error_plan=plan["subscription_type"], value=value)
    db.update_plan_price(plan["subscription_type"], price)
    set_message(TEXTS["messages"]["plan_saved"], price=format_price(price))
    return redirect(url_for("admin_plans"))


# ---------------------------------------------------------------------------
# Admin: reports. All of them are read-only and count only held workouts.
# ---------------------------------------------------------------------------

def read_period():
    """The dates of the reports, from the address. Without dates: the last 30 days.

    "error" is a text when the dates are not good, and then no report is shown.
    """
    now = rules.get_now()
    today = now.date()
    shortcuts = rules.report_shortcuts(today)
    period = {"now": now, "today": today, "shortcuts": shortcuts, "error": None,
              "first": shortcuts["days"][0], "last": today}
    if "from" not in request.args and "to" not in request.args:
        return period

    first, last = read_date("from"), read_date("to")
    if first is None or last is None:
        period["error"] = TEXTS["admin_reports"]["errors"]["invalid"]
    elif first > last:
        period["error"] = TEXTS["admin_reports"]["errors"]["order"]
    elif first > today:
        period["error"] = TEXTS["admin_reports"]["errors"]["future"]
    else:
        period["first"], period["last"] = first, min(last, today)
    return period


@app.route("/admin/reports")
@admin_required
def admin_reports():
    """Overview: the current state, and the numbers of the chosen dates."""
    period = read_period()
    numbers = None
    if not period["error"]:
        numbers = studio_numbers(period["first"], period["last"], period["now"])
    return render_template("admin_reports.html", period=period, numbers=numbers)


@app.route("/admin/reports/slots")
@admin_required
def admin_report_slots():
    """Report 1: occupancy of each fixed slot."""
    period, rows = read_period(), []
    if not period["error"]:
        rows = rules.slots_report(
            db.get_slot_totals(period["first"], period["last"], period["now"]))
    return render_template("admin_report_slots.html", period=period, rows=rows)


@app.route("/admin/reports/ages")
@admin_required
def admin_report_ages():
    """Report 2: which hours each age group prefers. Ages are on the day of viewing."""
    period, groups, held = read_period(), [], 0
    if not period["error"]:
        dates = (period["first"], period["last"], period["now"])
        held = db.get_held_totals(*dates)["held"]
        groups = rules.ages_report(db.get_held_registrations(*dates), period["today"])
    return render_template("admin_report_ages.html", period=period, groups=groups, held=held)


@app.route("/admin/reports/trainers")
@admin_required
def admin_report_trainers():
    """Report 3: the activity of each trainer."""
    period, rows = read_period(), []
    if not period["error"]:
        rows = rules.trainers_report(
            db.get_trainer_totals(period["first"], period["last"], period["now"]))
    return render_template("admin_report_trainers.html", period=period, rows=rows)


if __name__ == "__main__":
    app.run(debug=True)
