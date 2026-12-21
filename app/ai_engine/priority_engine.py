from datetime import datetime, date


TASK_WEIGHTS = {
    "exam": 25,
    "project": 23,
    "assignment": 20,
    "quiz": 18,
    "homework": 17,
    "lab": 16,
    "revision": 12,
    "reading": 10,
    "study": 10
}


def calculate_urgency(due_date, today=None):

    if due_date is None:
        return 5

    if today is None:
        today = date.today()

    if isinstance(due_date, datetime):
        due_date = due_date.date()

    if isinstance(today, datetime):
        today = today.date()

    days_remaining = (due_date - today).days

    if days_remaining <= 0:
        return 40

    if days_remaining <= 1:
        return 38

    if days_remaining <= 3:
        return 34

    if days_remaining <= 7:
        return 26

    if days_remaining <= 14:
        return 18

    if days_remaining <= 30:
        return 10

    return 5


def calculate_importance(task_type):

    return TASK_WEIGHTS.get(
        str(task_type).lower(),
        10
    )


def calculate_difficulty(difficulty):

    difficulty = max(
        1,
        min(5, int(difficulty or 3))
    )

    return difficulty * 3


def calculate_workload(remaining_minutes):

    remaining_minutes = max(
        0,
        remaining_minutes
    )

    return min(
        15,
        remaining_minutes / 12
    )


def calculate_progress(
    estimated_minutes,
    completed_minutes
):

    estimated_minutes = max(
        1,
        estimated_minutes
    )

    completion_ratio = min(
        1,
        max(
            0,
            completed_minutes / estimated_minutes
        )
    )

    return 5 * (1 - completion_ratio)


def get_priority_level(score):

    if score >= 80:
        return "Critical"

    if score >= 60:
        return "High"

    if score >= 40:
        return "Medium"

    if score >= 20:
        return "Low"

    return "Optional"


def calculate_priority(
    task_type,
    due_date,
    difficulty=3,
    estimated_minutes=60,
    completed_minutes=0,
    completed=False,
    today=None
):

    estimated_minutes = max(
        1,
        int(estimated_minutes or 60)
    )

    completed_minutes = max(
        0,
        int(completed_minutes or 0)
    )

    remaining_minutes = max(
        0,
        estimated_minutes - completed_minutes
    )

    if completed:

        return {
            "score": 0,
            "level": "Completed",
            "remaining_minutes": 0,
            "breakdown": {
                "urgency": 0,
                "importance": 0,
                "difficulty": 0,
                "workload": 0,
                "progress": 0
            }
        }

    urgency = calculate_urgency(
        due_date,
        today
    )

    importance = calculate_importance(
        task_type
    )

    difficulty_score = calculate_difficulty(
        difficulty
    )

    workload = calculate_workload(
        remaining_minutes
    )

    progress = calculate_progress(
        estimated_minutes,
        completed_minutes
    )

    score = round(
        min(
            100,
            urgency
            + importance
            + difficulty_score
            + workload
            + progress
        ),
        1
    )

    return {
        "score": score,
        "level": get_priority_level(score),
        "remaining_minutes": remaining_minutes,
        "breakdown": {
            "urgency": urgency,
            "importance": importance,
            "difficulty": difficulty_score,
            "workload": round(workload, 1),
            "progress": round(progress, 1)
        }
    }