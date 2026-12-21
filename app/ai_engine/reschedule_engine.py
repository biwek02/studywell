from datetime import datetime


def detect_missed_sessions(sessions, now=None):

    now = now or datetime.now()

    return [
        session
        for session in sessions
        if session["status"] == "pending"
        and session["end_time"] <= now
    ]


def calculate_unfinished_minutes(session):

    planned = session.get("planned_minutes", 0)
    actual = session.get("actual_minutes", 0) or 0

    return max(0, planned - actual)


def analyze_missed_sessions(sessions, now=None):

    missed_sessions = detect_missed_sessions(
        sessions, now
    )

    affected_tasks = {}
    total_minutes = 0

    for session in missed_sessions:

        task_id = session["task_id"]

        unfinished = calculate_unfinished_minutes(
            session
        )

        total_minutes += unfinished

        if task_id not in affected_tasks:

            affected_tasks[task_id] = {
                "task_id": task_id,
                "missed_sessions": 0,
                "unfinished_minutes": 0
            }

        affected_tasks[task_id]["missed_sessions"] += 1

        affected_tasks[task_id]["unfinished_minutes"] += (
            unfinished
        )

    return {
        "requires_rescheduling": bool(missed_sessions),
        "missed_session_ids": [
            session["id"]
            for session in missed_sessions
        ],
        "total_missed_sessions": len(missed_sessions),
        "total_unfinished_minutes": total_minutes,
        "affected_tasks": list(affected_tasks.values())
    }