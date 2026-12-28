"""The studio's rules as plain calculations: time, subscription, quotas and costs.

No SQL and no Flask here. A "workout" is a dict from db.get_workouts (or a similar
query), and "registrations" is the list from db.get_registrations of one trainee.
"""

import calendar
from datetime import datetime, time, timedelta
from decimal import Decimal

WORKOUT_DURATION_MINUTES = 60   # every workout lasts the same time
DAYS_AHEAD = 14                 # how far ahead a trainee can see and register
REGULAR_CAPACITY = 20           # places in a regular workout
REGULAR_PER_WEEK = 3            # active regular registrations, Sunday to Saturday
FREE_SPECIAL_PER_MONTH = 2      # active special registrations without payment
ENDING_SOON_DAYS = 7            # when to suggest extending the subscription
FREE = Decimal("0.00")


# ---------------------------------------------------------------------------
# Time
# ---------------------------------------------------------------------------

def get_now():
    """The current time. The whole site asks here, so tests can replace it."""
    return datetime.now()


def add_times(workout):
    """Add "start" and "end" (datetime) to a workout row."""
    start_time = workout["start_time"]
    if isinstance(start_time, time):
        start_time = timedelta(hours=start_time.hour, minutes=start_time.minute)
    # MySQL TIME usually arrives as a timedelta: the time that passed since midnight.
    workout["start"] = datetime.combine(workout["workout_date"], time.min) + start_time
    workout["end"] = workout["start"] + timedelta(minutes=WORKOUT_DURATION_MINUTES)
    return workout


def week_start(day):
    """The Sunday that opens the week of this day (Python counts Monday as 0)."""
    return day - timedelta(days=(day.weekday() + 1) % 7)


def add_months(day, months):
    """The same day some months later, or the last day of a shorter month."""
    month_index = day.month - 1 + months
    year = day.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return day.replace(year=year, month=month, day=min(day.day, last_day))


# ---------------------------------------------------------------------------
# Subscription
# ---------------------------------------------------------------------------

def subscription_state(trainee):
    """"pending", "no_subscription", "no_health" or "valid". Used by every page.

    Valid means: approved, health declaration signed, and a purchase that covers today.
    """
    if trainee["admin_approval_status"] != "APPROVED":
        return "pending"
    if not trainee["has_current_purchase"]:
        return "no_subscription"
    if not trainee["health_declaration"]:
        return "no_health"
    return "valid"


def is_ending_soon(trainee, today):
    """True if the last purchase ends within 7 days from today."""
    last_end = trainee["last_end_date"]
    return last_end is not None and 0 <= (last_end - today).days <= ENDING_SOON_DAYS


def purchase_dates(last_end, today, months):
    """Start and end date of a new purchase."""
    if last_end is not None and last_end >= today:
        start = last_end + timedelta(days=1)
    else:
        start = today
    return start, add_months(start, months) - timedelta(days=1)


# ---------------------------------------------------------------------------
# Quotas
# ---------------------------------------------------------------------------

def count_regular(registrations, day):
    """Active regular registrations in the week of this day, by workout date."""
    sunday = week_start(day)
    saturday = sunday + timedelta(days=6)
    return sum(1 for r in registrations
               if r["my_status"] == "ACTIVE" and r["slot_type"] == "REGULAR"
               and sunday <= r["workout_date"] <= saturday)


def count_free_special(registrations, day):
    """Active special registrations without payment in the month of this day."""
    return sum(1 for r in registrations
               if r["my_status"] == "ACTIVE" and r["slot_type"] == "SPECIAL"
               and r["my_amount"] == 0
               and (r["workout_date"].year, r["workout_date"].month) == (day.year, day.month))


def quotas(registrations, day):
    """The numbers for the two quota meters, for the week and month of this day."""
    return {
        "regular_used": count_regular(registrations, day),
        "regular_reset": week_start(day) + timedelta(days=7),
        "special_used": count_free_special(registrations, day),
        "special_reset": add_months(day.replace(day=1), 1),
    }


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

def workout_cost(workout, registrations):
    """What this trainee pays for this workout now."""
    if workout["slot_type"] == "REGULAR":
        return FREE
    if count_free_special(registrations, workout["workout_date"]) < FREE_SPECIAL_PER_MONTH:
        return FREE
    return workout["registration_fee"]


def row_state(workout, registrations):
    """The state of a workout for this trainee. The first match wins."""
    if workout["my_status"] == "ACTIVE":
        return "registered"
    if workout["my_status"] == "CANCELED":
        return "canceled"
    if workout["registered"] >= workout["capacity"]:
        return "full"
    if workout["slot_type"] == "REGULAR":
        if count_regular(registrations, workout["workout_date"]) >= REGULAR_PER_WEEK:
            return "week_full"
        return "regular"
    if workout_cost(workout, registrations) > 0:
        return "paid"
    return "free"


CAN_REGISTER = ["regular", "free", "paid"]

# Names of the messages for the two states that already have a registration row.
PROBLEM_NAMES = {"registered": "registered_already", "canceled": "canceled_before"}


def registration_problem(trainee, workout, registrations, now):
    """Why this trainee cannot register for this workout, or None if they can."""
    if subscription_state(trainee) != "valid":
        return "no_subscription"
    if workout["start"] <= now:
        return "started"
    if workout["start"] > now + timedelta(days=DAYS_AHEAD):
        return "too_early"
    state = row_state(workout, registrations)
    return None if state in CAN_REGISTER else PROBLEM_NAMES.get(state, state)


def history_state(workout, now):
    """For "my registrations": "upcoming", "canceled", "now" or "done"."""
    if workout["my_status"] == "CANCELED":
        return "canceled"
    if workout["start"] > now:
        return "upcoming"
    return "now" if workout["end"] > now else "done"


# ---------------------------------------------------------------------------
# Schedule filters
# ---------------------------------------------------------------------------

def part_of_day(workout):
    """Morning before 12:00, noon 12:00-16:59, evening from 17:00."""
    hour = workout["start"].hour
    if hour < 12:
        return "morning"
    return "noon" if hour < 17 else "evening"


def matches_filters(workout, filters):
    """True if the workout fits every filter that was chosen (an empty filter fits all)."""
    if filters["kind"] and workout["slot_type"] != filters["kind"]:
        return False
    if filters["type"] and str(workout["type_number"]) != filters["type"]:
        return False
    if filters["trainer"] and workout["trainer_name"] != filters["trainer"]:
        return False
    if filters["difficulty"] and str(workout["difficulty_level"]) != filters["difficulty"]:
        return False
    if filters["hours"] and part_of_day(workout) != filters["hours"]:
        return False
    if filters["free"] and workout["registered"] >= workout["capacity"]:
        return False
    return True
