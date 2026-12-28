from flask import (
    Blueprint,
    render_template,
    jsonify
)

from flask_login import login_required

from sqlalchemy import func

from app.models import (
    Course,
    Task,
    FocusSession,
    StudySession,
    Availability
)

from app.ai_engine.priority_engine import calculate_priority
from app.ownership.service import owned_query


dashboard_bp = Blueprint(
    "dashboard",
    __name__
)


# ============================================================
# PERSONAL STUDENT DASHBOARD
# ============================================================

@dashboard_bp.route("/")
@login_required
def index():

    courses = owned_query(Course).order_by(
        Course.name.asc()
    ).all()

    course_count = len(courses)

    tasks = owned_query(Task).filter_by(confirmed=True, completed=False).all()
    pending_tasks = len(tasks)
    ranked = [(task, calculate_priority(
        task.task_type, task.due_date, task.course.difficulty,
        task.estimated_minutes, task.completed_minutes
    )) for task in tasks]
    ranked.sort(key=lambda pair: pair[1]["score"], reverse=True)
    available = owned_query(Availability).filter_by(is_active=True).first()
    upcoming = owned_query(StudySession).filter(
        StudySession.status.in_(["in_progress", "paused", "active", "pending"]),
        StudySession.task.has(completed=False, confirmed=True)
    ).first()

    completed_tasks = owned_query(Task).filter_by(
        completed=True
    ).count()

    focused_seconds = owned_query(
        FocusSession
    ).with_entities(

        func.coalesce(
            func.sum(FocusSession.focused_seconds),
            0
        )

    ).scalar()

    study_hours = round(
        focused_seconds / 3600,
        1
    )

    # Each completed timer unlocks one opportunity to choose a reward.
    rewards_earned = owned_query(FocusSession).filter(
        FocusSession.completed.is_(True),
        FocusSession.target_seconds > 0,
        FocusSession.focused_seconds >= FocusSession.target_seconds,
    ).count()

    return render_template(

        "dashboard/index.html",

        courses=courses,
        ranked=ranked[:3],
        available=available,
        upcoming=upcoming,

        course_count=course_count,

        pending_tasks=pending_tasks,

        completed_tasks=completed_tasks,

        study_hours=study_hours,

        rewards_earned=rewards_earned

    )


# ============================================================
# APPLICATION HEALTH CHECK
# ============================================================

@dashboard_bp.route("/health")
def health():

    return jsonify({

        "status": "running",

        "application": "Study Well",

        "version": "0.1.0"

    })