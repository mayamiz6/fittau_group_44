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


# ---------------------------------------------------------------------------
# Admin: the weekly schedule
# ---------------------------------------------------------------------------

def slot_start(slot, sunday):
    """When a fixed slot starts in the week that opens on this Sunday (day 1 = Sunday)."""
    day = sunday + timedelta(days=slot["day_of_week"] - 1)
    return datetime.combine(day, time.min) + slot["start_time"]


def registration_opens(workout):
    """The day from which trainees can register: 14 days before the workout."""
    return workout["workout_date"] - timedelta(days=DAYS_AHEAD)


def is_open_for_registration(workout, now):
    """True unless the workout is still more than 14 days ahead."""
    return workout["start"] <= now + timedelta(days=DAYS_AHEAD)


def build_week(slots, workouts, sunday, now):
    """Seven days with their fixed slots. Each slot has a workout, or is free or passed."""
    by_slot = {(w["start"], w["slot_type"]): w for w in workouts}
    week = [{"date": sunday + timedelta(days=i), "slots": []} for i in range(7)]
    for slot in slots:
        start = slot_start(slot, sunday)
        week[slot["day_of_week"] - 1]["slots"].append({
            "start": start,
            "slot_type": slot["slot_type"],
            "workout": by_slot.get((start, slot["slot_type"])),
            "passed": start <= now,
        })
    return week


def free_slots(slots, taken, sunday, now):
    """Slots of this week without a workout whose time has not passed.

    taken is a set of (start, slot type) of the scheduled workouts.
    """
    starts = [(slot_start(slot, sunday), slot["slot_type"]) for slot in slots]
    return [item for item in starts if item[0] > now and item not in taken]


def first_free_week(slots, taken, now):
    """The Sunday of the first week that still has a free slot."""
    sunday = week_start(now.date())
    while slots and not free_slots(slots, taken, sunday, now):
        sunday += timedelta(days=7)
    return sunday


def scheduled_until(slots, taken, now):
    """The last date up to which every slot has a workout, or None if one is free today."""
    if not slots:
        return None
    sunday = first_free_week(slots, taken, now)
    first_free = min(free_slots(slots, taken, sunday, now))[0].date()
    return first_free - timedelta(days=1) if first_free > now.date() else None


# ---------------------------------------------------------------------------
# Admin: trainees
# ---------------------------------------------------------------------------

def is_new_trainee(trainee, today):
    """True during the first month of the first subscription."""
    first = trainee["first_start_date"]
    return first is not None and first <= today < add_months(first, 1)


def in_trainee_tab(trainee, tab, today):
    """Does this approved trainee belong to the tab: all, active, inactive or new?"""
    if tab == "new":
        return is_new_trainee(trainee, today)
    if tab == "active":
        return subscription_state(trainee) == "valid"
    if tab == "inactive":
        return subscription_state(trainee) != "valid"
    return True


# ---------------------------------------------------------------------------
# Admin: reports
# ---------------------------------------------------------------------------

REPORT_DAYS = 30                           # the default period, today included
PARTS_OF_DAY = ["morning", "noon", "evening"]
AGE_GROUPS = [25, 35, 45, 55, None]        # the oldest age in each group, None = no limit


def report_shortcuts(today):
    """The ready-made periods of the reports: name -> (first day, last day)."""
    return {
        "days": (today - timedelta(days=REPORT_DAYS - 1), today),
        "month": (today.replace(day=1), today),
        "three_months": (add_months(today, -3), today),
    }


def percent(part, whole):
    """What percent of the whole this part is. 0 when there is nothing to divide by."""
    return float(100 * part / whole) if whole else 0


def age_on(birth_date, day):
    """Age in full years. A year is taken off if this year's birthday is still ahead."""
    before_birthday = (day.month, day.day) < (birth_date.month, birth_date.day)
    return day.year - birth_date.year - before_birthday


def age_group(age):
    """The place of the group in AGE_GROUPS: 0 for up to 25, 1 for 26-35, and so on."""
    for index, oldest in enumerate(AGE_GROUPS):
        if oldest is None or age <= oldest:
            return index


def slots_report(rows):
    """Report 1: average and occupancy of each fixed slot, the most popular first."""
    for row in rows:
        row["average"] = float(row["active"] / row["held"])
        row["occupancy"] = percent(row["active"], row["places"])
        row["width"] = percent(row["average"], REGULAR_CAPACITY)
    # On a tie, the earlier day and time comes first.
    return sorted(rows, key=lambda r: (-r["average"], r["day_of_week"], r["start_time"]))


def ages_report(registrations, today):
    """Report 2: the active registrations in five age groups, also groups without any."""
    groups = [{"trainees": set(), "registrations": 0, "special": 0, "paid": FREE,
               "morning": 0, "noon": 0, "evening": 0} for _ in AGE_GROUPS]
    for registration in registrations:
        group = groups[age_group(age_on(registration["birth_date"], today))]
        group["trainees"].add(registration["trainee_id"])  # a set keeps each trainee once
        group["registrations"] += 1
        group["special"] += registration["slot_type"] == "SPECIAL"
        group["paid"] += registration["amount_paid"]
        group[part_of_day(registration)] += 1

    # The highest column of the chart is 100%.
    highest = max(group[part] for group in groups for part in PARTS_OF_DAY)
    for group in groups:
        group["trainees"] = len(group["trainees"])
        group["heights"] = {part: percent(group[part], highest) for part in PARTS_OF_DAY}
    return groups


def trainers_report(rows):
    """Report 3: the workouts of each trainer, the highest total first."""
    for row in rows:
        row["total"] = row["regular"] + row["special"]
    highest = max((row["total"] for row in rows), default=0)
    for row in rows:
        row["regular_width"] = percent(row["regular"], highest)
        row["special_width"] = percent(row["special"], highest)
    return sorted(rows, key=lambda r: (-r["total"], r["full_name"]))
