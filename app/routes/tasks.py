from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    current_app
)

from flask_login import login_required

from app.extensions import db

from app.services.task_service import (
    get_confirmed_tasks
)

from app.services.priority_service import (
    refresh_all_priorities,
    get_task_priority_label
)


tasks_bp = Blueprint(
    "tasks",
    __name__,
    url_prefix="/tasks"
)


@tasks_bp.route("/")
@login_required
def index():

    tasks = get_confirmed_tasks()

    tasks = sorted(
        tasks,
        key=lambda task: (
            bool(task.completed),
            -(task.priority or 0),
            task.due_date is None,
            task.due_date,
            task.id
        )
    )

    pending_count = sum(
        not task.completed
        for task in tasks
    )

    completed_count = sum(
        bool(task.completed)
        for task in tasks
    )

    total_minutes = sum(
        task.remaining_minutes
        for task in tasks
        if not task.completed
    )

    critical_count = sum(
        not task.completed
        and (task.priority or 0) >= 80
        for task in tasks
    )

    return render_template(
        "tasks/index.html",
        tasks=tasks,
        pending_count=pending_count,
        completed_count=completed_count,
        total_minutes=total_minutes,
        critical_count=critical_count,
        get_task_priority_label=get_task_priority_label
    )


@tasks_bp.route(
    "/refresh-priorities",
    methods=["POST"]
)
@login_required
def refresh_priorities():

    try:

        count = refresh_all_priorities()

        flash(
            f"AI recalculated priorities for {count} tasks.",
            "success"
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Priority calculation failed"
        )

        flash(
            "Unable to update task priorities.",
            "error"
        )

    return redirect(
        url_for("tasks.index")
    )