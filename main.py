"""FITTAU website: Flask entry point.

The marketing page reads workout types and plan prices from MySQL (see db.py).
Registration and login come in later steps.
"""

from datetime import date
from urllib.parse import urlparse

from flask import Flask, redirect, render_template, request, url_for

import db
from texts.he import TEXTS

app = Flask(__name__)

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
    """Marketing page: hero, about, special workout types, plan prices, FAQ.

    If MySQL is unavailable, the page still loads: the data sections show a short
    Hebrew message (db_error=True) and the technical error goes to the server log only.
    """
    try:
        workout_types = db.get_special_workout_types()
        plans = db.get_subscription_plans()
    except db.DatabaseUnavailable as error:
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


if __name__ == "__main__":
    app.run(debug=True)
