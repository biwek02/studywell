import re

from app.extensions import db
from app.models import Course

from app.ownership.service import (
    owned_query,
    get_owned_or_404,
    assign_ownership
)


def validate_course(data):

    name = data.get("name", "").strip()
    code = data.get("code", "").strip().upper()

    if not name or len(name) > 150:

        raise ValueError(
            "Enter a valid course name."
        )

    if not code or len(code) > 30:

        raise ValueError(
            "Enter a valid course code."
        )

    try:

        credits = int(data.get("credits", 3))
        difficulty = int(data.get("difficulty", 3))

    except (ValueError, TypeError):

        raise ValueError(
            "Credits and difficulty must be numbers."
        )

    if not 1 <= credits <= 10:

        raise ValueError(
            "Credits must be between 1 and 10."
        )

    if not 1 <= difficulty <= 5:

        raise ValueError(
            "Difficulty must be between 1 and 5."
        )

    color = data.get("color", "#4f46e5")

    if not re.fullmatch(
        r"#[0-9a-fA-F]{6}",
        color
    ):

        raise ValueError("Invalid course color.")

    return {
        "name": name,
        "code": code,
        "credits": credits,
        "difficulty": difficulty,
        "color": color
    }


# ============================================================
# GET CURRENT USER'S COURSES
# ============================================================

def get_all_courses():

    return owned_query(Course).order_by(

        Course.created_at.desc()

    ).all()


# ============================================================
# CREATE COURSE
# ============================================================

def create_course(data):

    values = validate_course(data)

    course = Course(**values)

    assign_ownership(course)

    try:

        db.session.add(course)

        db.session.commit()

        return course

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# UPDATE OWNED COURSE
# ============================================================

def update_course(course, data):

    course = get_owned_or_404(
        Course,
        course.id
    )

    values = validate_course(data)

    try:

        for key, value in values.items():

            setattr(course, key, value)

        db.session.commit()

        return course

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# DELETE OWNED COURSE
# ============================================================

def delete_course(course):

    course = get_owned_or_404(
        Course,
        course.id
    )

    try:

        db.session.delete(course)

        db.session.commit()

    except Exception:

        db.session.rollback()

        raise