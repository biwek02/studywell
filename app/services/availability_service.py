from datetime import datetime

from app.extensions import db
from app.models import Availability

from app.ownership.service import (
    owned_query,
    get_owned_or_404,
    assign_ownership
)


DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]


# ============================================================
# GET CURRENT USER'S AVAILABILITY
# ============================================================

def get_all_availability():

    return owned_query(Availability).order_by(

        Availability.day_of_week,

        Availability.start_time

    ).all()


# ============================================================
# VALIDATE AVAILABILITY
# ============================================================

def validate_availability(data, exclude_id=None):

    try:

        day = int(
            data.get("day_of_week", "")
        )

        start = datetime.strptime(
            data.get("start_time", ""),
            "%H:%M"
        ).time()

        end = datetime.strptime(
            data.get("end_time", ""),
            "%H:%M"
        ).time()

    except (ValueError, TypeError):

        raise ValueError(
            "Enter a valid day and time."
        )

    if not 0 <= day <= 6:

        raise ValueError(
            "Invalid day selected."
        )

    if start >= end:

        raise ValueError(
            "End time must be after start time."
        )

    # Check overlapping slots belonging to
    # the current student only.

    query = owned_query(Availability).filter(

        Availability.day_of_week == day,

        Availability.start_time < end,

        Availability.end_time > start,

        Availability.is_active.is_(True)

    )

    if exclude_id is not None:

        query = query.filter(

            Availability.id != exclude_id

        )

    if query.first():

        raise ValueError(
            "This time overlaps an existing study slot."
        )

    return day, start, end


# ============================================================
# CREATE AVAILABILITY
# ============================================================

def create_availability(data):

    day, start, end = validate_availability(data)

    slot = Availability(

        day_of_week=day,

        start_time=start,

        end_time=end,

        is_active=True

    )

    assign_ownership(slot)

    try:

        db.session.add(slot)

        db.session.commit()

        return slot

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# UPDATE AVAILABILITY
# ============================================================

def update_availability(slot, data):

    slot = get_owned_or_404(

        Availability,

        slot.id

    )

    day, start, end = validate_availability(

        data,

        exclude_id=slot.id

    )

    try:

        slot.day_of_week = day

        slot.start_time = start

        slot.end_time = end

        db.session.commit()

        return slot

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# DELETE AVAILABILITY
# ============================================================

def delete_availability(slot):

    slot = get_owned_or_404(

        Availability,

        slot.id

    )

    try:

        db.session.delete(slot)

        db.session.commit()

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# CALCULATE STUDY SLOT DURATION
# ============================================================

def calculate_slot_minutes(slot):

    start = (

        slot.start_time.hour * 60

        + slot.start_time.minute

    )

    end = (

        slot.end_time.hour * 60

        + slot.end_time.minute

    )

    return max(0, end - start)


# ============================================================
# WEEKLY STUDY TIME
# ============================================================

def calculate_weekly_minutes(slots):

    return sum(

        calculate_slot_minutes(slot)

        for slot in slots

        if slot.is_active

    )


# ============================================================
# GET PERSONAL WEEKLY AVAILABILITY
# ============================================================

def get_weekly_availability():

    slots = get_all_availability()

    weekly = {

        day: [] for day in range(7)

    }

    for slot in slots:

        if slot.is_active:

            weekly[slot.day_of_week].append(slot)

    return weekly