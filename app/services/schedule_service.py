from datetime import datetime

from app.extensions import db

from app.models import (
    Task,
    Availability,
    StudySession
)

from app.ownership.service import (
    owned_query
)

from app.ai_engine.scheduler import generate_schedule

from app.services.priority_service import (
    calculate_task_priority
)


# ============================================================
# GENERATE PERSONAL STUDY SCHEDULE
# ============================================================

def create_study_schedule(
    days=7,
    session_minutes=50,
    break_minutes=10,
    max_daily_minutes=240
):

    # Prevent excessive or invalid scheduling requests.

    if not 1 <= days <= 30:
        raise ValueError(
            "Planning period must be between 1 and 30 days."
        )

    if not 5 <= session_minutes <= 180:
        raise ValueError("Invalid study session duration.")

    if not 0 <= break_minutes <= 60:
        raise ValueError("Invalid break duration.")

    if not 5 <= max_daily_minutes <= 480:
        raise ValueError("Invalid daily study limit.")

    now = datetime.now()

    # Retrieve only the current student's tasks.

    tasks = owned_query(Task).filter_by(

        confirmed=True,

        completed=False

    ).all()

    # Retrieve only the current student's availability.

    slots = owned_query(Availability).filter_by(

        is_active=True

    ).all()

    if not tasks:

        raise ValueError(
            "No pending academic tasks available."
        )

    if not slots:

        raise ValueError(
            "Add your study availability first."
        )

    try:

        existing_sessions = owned_query(
            StudySession
        ).filter(

            StudySession.status != "pending"

        ).all()

        busy_sessions = []

        reserved_minutes = {}

        for session in existing_sessions:

            if (
                session.end_time > now
                and session.status in (
                    "in_progress",
                    "active",
                    "paused",
                    "completed"
                )
            ):

                busy_sessions.append({

                    "start": session.start_time,

                    "end": session.end_time

                })

            if session.status in (
                "in_progress",
                "active",
                "paused"
            ):

                reserved_minutes[session.task_id] = (

                    reserved_minutes.get(
                        session.task_id, 0
                    )

                    + max(

                        0,

                        session.planned_minutes
                        - (session.actual_minutes or 0)

                    )

                )

        task_data = []

        for task in tasks:

            result = calculate_task_priority(task)

            task.priority = result["score"]

            task_data.append({

                "id": task.id,

                "title": task.title,

                "due_date": task.due_date,

                "priority": task.priority,

                "remaining_minutes": max(

                    0,

                    task.remaining_minutes

                    - reserved_minutes.get(task.id, 0)

                )

            })

        availability = {

            day: [] for day in range(7)

        }

        for slot in slots:

            availability[slot.day_of_week].append({

                "start": slot.start_time,

                "end": slot.end_time

            })

        # Generate a personalized schedule.

        result = generate_schedule(

            tasks=task_data,

            availability=availability,

            start_date=now.date(),

            days=days,

            session_minutes=session_minutes,

            break_minutes=break_minutes,

            max_daily_minutes=max_daily_minutes,

            busy_sessions=busy_sessions,

            now=now

        )

        # Verify generated task ownership.

        allowed_task_ids = {

            task.id for task in tasks

        }

        for item in result["sessions"]:

            if item["task_id"] not in allowed_task_ids:

                raise ValueError(
                    "Invalid task in generated schedule."
                )

        # Remove ONLY this student's pending sessions.

        pending_sessions = owned_query(
            StudySession
        ).filter_by(

            status="pending"

        ).all()

        for session in pending_sessions:

            db.session.delete(session)

        # Save the newly generated sessions.

        for item in result["sessions"]:

            session = StudySession(

                task_id=item["task_id"],

                start_time=item["start_time"],

                end_time=item["end_time"],

                planned_minutes=item["planned_minutes"],

                actual_minutes=0,

                status="pending",

                reschedule_count=0

            )

            db.session.add(session)

        db.session.commit()

        return result

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# GET CURRENT USER'S STUDY SCHEDULE
# ============================================================

def get_study_schedule():

    return owned_query(StudySession).order_by(

        StudySession.start_time.asc()

    ).all()


# ============================================================
# GROUP SESSIONS BY DATE
# ============================================================

def group_schedule_by_date(sessions):

    grouped = {}

    for session in sessions:

        day = session.start_time.date()

        grouped.setdefault(

            day,

            []

        ).append(session)

    return grouped