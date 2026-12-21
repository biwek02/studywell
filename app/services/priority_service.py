from app.extensions import db

from app.models import Task

from app.ownership.service import (
    owned_query
)

from app.ai_engine.priority_engine import (
    calculate_priority,
    get_priority_level
)


# ============================================================
# CALCULATE INDIVIDUAL TASK PRIORITY
# ============================================================

def calculate_task_priority(task):

    difficulty = 3

    if task.course:

        difficulty = task.course.difficulty or 3

    return calculate_priority(

        task_type=task.task_type,

        due_date=task.due_date,

        difficulty=difficulty,

        estimated_minutes=task.estimated_minutes,

        completed_minutes=task.completed_minutes,

        completed=task.completed

    )


# ============================================================
# REFRESH CURRENT USER'S TASK PRIORITIES
# ============================================================

def refresh_all_priorities():

    tasks = owned_query(Task).filter_by(

        confirmed=True

    ).all()

    try:

        for task in tasks:

            result = calculate_task_priority(task)

            task.priority = result["score"]

        db.session.commit()

    except Exception:

        db.session.rollback()

        raise

    return len(tasks)


# ============================================================
# GET CURRENT USER'S PRIORITIZED TASKS
# ============================================================

def get_prioritized_tasks():

    return owned_query(Task).filter_by(

        confirmed=True,

        completed=False

    ).order_by(

        Task.priority.desc(),

        Task.due_date.is_(None),

        Task.due_date.asc(),

        Task.id.asc()

    ).all()


# ============================================================
# TASK PRIORITY LABEL
# ============================================================

def get_task_priority_label(task):

    if task.completed:

        return "Completed"

    return get_priority_level(

        task.priority or 0

    )