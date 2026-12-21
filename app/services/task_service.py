from datetime import datetime

from app.extensions import db
from app.models import Task, Course

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)

ALLOWED_TYPES = {
    "exam",
    "quiz",
    "homework",
    "assignment",
    "project",
    "lab",
    "reading",
    "revision",
    "study"
}


def calculate_initial_priority(task_type):

    priorities = {
        "exam": 5,
        "project": 4,
        "assignment": 4,
        "homework": 3,
        "quiz": 3,
        "lab": 3,
        "revision": 2,
        "reading": 2,
        "study": 2
    }

    return priorities.get(task_type, 2)


def validate_task(data):

    title = str(data.get("title", "")).strip()

    if not title or len(title) > 200:
        raise ValueError("Invalid task title.")

    task_type = data.get("task_type", "study")

    if task_type not in ALLOWED_TYPES:
        raise ValueError("Invalid task category.")

    try:

        minutes = int(
            data.get("estimated_minutes", 45)
        )

    except (TypeError, ValueError):

        raise ValueError("Invalid study duration.")

    if not 5 <= minutes <= 1440:
        raise ValueError(
            "Study duration must be between "
            "5 and 1440 minutes."
        )

    due_date = None

    raw_date = data.get("due_date")

    if raw_date:

        try:

            due_date = datetime.strptime(
                raw_date,
                "%Y-%m-%d"
            )

        except ValueError:

            raise ValueError(
                f"Invalid deadline for {title}."
            )

    return {
        "title": title,
        "task_type": task_type,
        "due_date": due_date,
        "estimated_minutes": minutes,
        "description": str(
            data.get("description", "")
        )[:10000]
    }


def save_confirmed_tasks(course_id, task_data):

    course = get_owned_or_404(
        Course,
        course_id
    )

    course_id = course.id

    if not isinstance(task_data, list):
        raise ValueError("Invalid task data.")

    if len(task_data) > 200:
        raise ValueError(
            "Maximum 200 tasks per submission."
        )

    validated = [
        validate_task(data)
        for data in task_data
    ]

    saved = 0
    skipped = 0

    try:

        for data in validated:

            existing = owned_query(Task).filter_by(
                course_id=course_id,
                title=data["title"],
                due_date=data["due_date"],
                task_type=data["task_type"]
            ).first()

            if existing:

                skipped += 1
                continue

            task = Task(
                course_id=course_id,
                title=data["title"],
                task_type=data["task_type"],
                description=data["description"],
                due_date=data["due_date"],
                estimated_minutes=data["estimated_minutes"],
                completed_minutes=0,
                priority=calculate_initial_priority(
                    data["task_type"]
                ),
                confirmed=True,
                completed=False,
                source="syllabus"
            )

            db.session.add(task)

            saved += 1

        db.session.commit()

    except Exception:

        db.session.rollback()
        raise

    return saved, skipped


def get_confirmed_tasks():

    return owned_query(Task).filter_by(

        confirmed=True

    ).order_by(

        Task.completed.asc(),

        Task.due_date.is_(None),

        Task.due_date.asc()

    ).all()