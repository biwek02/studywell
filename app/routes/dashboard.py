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
    RewardHistory
)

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

    pending_tasks = owned_query(Task).filter_by(
        completed=False
    ).count()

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

    rewards_earned = owned_query(
        RewardHistory
    ).count()

    return render_template(

        "dashboard/index.html",

        courses=courses,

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

        "application": "AI Study Management",

        "version": "0.1.0"

    })