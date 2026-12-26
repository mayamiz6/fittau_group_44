"""FITTAU website: Flask entry point.

This step contains only the design foundation and the marketing page.
Registration, login and the MySQL connection come in later steps.
"""

from datetime import date

from urllib.parse import urlparse

from flask import Flask, redirect, render_template, request, url_for

from texts.he import TEXTS

app = Flask(__name__)

# Display modes. The chosen one is kept in a cookie; light is the default.
THEMES = ["light", "dark", "eran"]
DEFAULT_THEME = "light"
THEME_COOKIE = "fittau_theme"
THEME_COOKIE_MAX_AGE = 60 * 60 * 24 * 365  # one year, in seconds


# ---------------------------------------------------------------------------
# Data access
# For now these return sample data that matches FITTAU_seed_data.sql.
# Later each function will run a MySQL query and return the same shape,
# so the templates will not need to change.
# ---------------------------------------------------------------------------

def get_special_workout_types():
    """Special workout types (table special_workout_type)."""
    return [
        {"special_workout_type_number": 1, "workout_name": "פילאטיס", "difficulty_level": 2, "max_participants": 12, "price": 45},
        {"special_workout_type_number": 2, "workout_name": "יוגה", "difficulty_level": 2, "max_participants": 15, "price": 40},
        {"special_workout_type_number": 3, "workout_name": "קרוספיט", "difficulty_level": 4, "max_participants": 14, "price": 55},
        {"special_workout_type_number": 4, "workout_name": "אגרוף", "difficulty_level": 4, "max_participants": 10, "price": 50},
        {"special_workout_type_number": 5, "workout_name": "אינטרוולים עצימים", "difficulty_level": 5, "max_participants": 16, "price": 50},
        {"special_workout_type_number": 6, "workout_name": "אימון רצועות", "difficulty_level": 3, "max_participants": 8, "price": 60},
        {"special_workout_type_number": 7, "workout_name": "מתיחות וגמישות", "difficulty_level": 1, "max_participants": 20, "price": 30},
    ]


# Display order of the workout pills in the hero. It only sorts the names that come
# from get_special_workout_types(); a type that is not listed here (for example one an
# admin adds later) still appears, at the end.
HERO_TYPE_ORDER = ["פילאטיס", "יוגה", "קרוספיט", "אגרוף",
                   "אימון רצועות", "אינטרוולים עצימים", "מתיחות וגמישות"]


def order_for_hero(workout_types):
    """Return the workout types sorted for the hero pills (see HERO_TYPE_ORDER)."""
    def position(workout_type):
        name = workout_type["workout_name"]
        return HERO_TYPE_ORDER.index(name) if name in HERO_TYPE_ORDER else len(HERO_TYPE_ORDER)
    return sorted(workout_types, key=position)


def get_subscription_plans():
    """Subscription plans with their current price and length in months."""
    return [
        {"plan_type": "MONTHLY", "duration_months": 1, "price": 250},
        {"plan_type": "ANNUAL", "duration_months": 12, "price": 2400},
    ]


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
    return {
        "t": TEXTS,
        "current_year": date.today().year,
        "theme": theme,
        "next_theme": next_theme,
        "current_path": current_path,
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
    """Marketing page: hero, about, special workout types, plan prices, FAQ."""
    plans = get_subscription_plans()

    # How much the annual plan saves compared with paying monthly for a year.
    prices = {plan["plan_type"]: plan["price"] for plan in plans}
    annual_saving = None
    if "MONTHLY" in prices and "ANNUAL" in prices:
        annual_saving = prices["MONTHLY"] * 12 - prices["ANNUAL"]

    workout_types = get_special_workout_types()

    return render_template(
        "index.html",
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


if __name__ == "__main__":
    app.run(debug=True)
