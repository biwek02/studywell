from datetime import datetime, timedelta


def generate_schedule(
    tasks,
    availability,
    start_date=None,
    days=7,
    session_minutes=50,
    break_minutes=10,
    max_daily_minutes=240,
    busy_sessions=None,
    now=None
):

    now = now or datetime.now()
    start_date = start_date or now.date()
    busy_sessions = busy_sessions or []

    if not 1 <= days <= 30:
        raise ValueError("Invalid scheduling period.")

    if not 15 <= session_minutes <= 120:
        raise ValueError("Invalid session duration.")

    if not 0 <= break_minutes <= 60:
        raise ValueError("Invalid break duration.")

    if not 30 <= max_daily_minutes <= 720:
        raise ValueError("Invalid daily study limit.")

    remaining = {
        task["id"]: max(0, task["remaining_minutes"])
        for task in tasks
    }

    sessions = []

    for offset in range(days):

        current_date = start_date + timedelta(
            days=offset
        )

        day_start = datetime.combine(
            current_date,
            datetime.min.time()
        )

        day_end = day_start + timedelta(days=1)

        daily_minutes = 0

        # Account for existing study sessions
        for busy in busy_sessions:

            overlap_start = max(
                day_start,
                busy["start"]
            )

            overlap_end = min(
                day_end,
                busy["end"]
            )

            if overlap_end > overlap_start:

                daily_minutes += int(
                    (overlap_end - overlap_start)
                    .total_seconds() / 60
                )

        slots = sorted(
            availability.get(
                current_date.weekday(),
                []
            ),
            key=lambda slot: slot["start"]
        )

        next_allowed = max(day_start, now)

        for slot in slots:

            cursor = max(
                datetime.combine(
                    current_date,
                    slot["start"]
                ),
                next_allowed
            )

            slot_end = datetime.combine(
                current_date,
                slot["end"]
            )

            while cursor < slot_end:

                if daily_minutes >= max_daily_minutes:
                    break

                # Avoid existing sessions and their breaks
                overlapping = [
                    busy
                    for busy in busy_sessions
                    if busy["start"] <= cursor
                    < busy["end"] + timedelta(
                        minutes=break_minutes
                    )
                ]

                if overlapping:

                    cursor = max(
                        busy["end"] + timedelta(
                            minutes=break_minutes
                        )
                        for busy in overlapping
                    )

                    next_allowed = max(
                        next_allowed,
                        cursor
                    )

                    continue

                free_until = slot_end

                for busy in busy_sessions:

                    if busy["start"] > cursor:

                        free_until = min(
                            free_until,
                            busy["start"] - timedelta(
                                minutes=break_minutes
                            )
                        )

                free_minutes = int(
                    (free_until - cursor)
                    .total_seconds() / 60
                )

                if free_minutes <= 0:

                    future_busy = [
                        busy
                        for busy in busy_sessions
                        if busy["start"] > cursor
                        and busy["start"] < slot_end
                    ]

                    if not future_busy:
                        break

                    cursor = min(
                        busy["end"] + timedelta(
                            minutes=break_minutes
                        )
                        for busy in future_busy
                    )

                    next_allowed = max(
                        next_allowed,
                        cursor
                    )

                    continue

                # Find eligible academic tasks
                candidates = []

                for task in tasks:

                    if remaining[task["id"]] <= 0:
                        continue

                    due = task.get("due_date")

                    if isinstance(due, datetime):
                        due = due.date()

                    if due and due < current_date:
                        continue

                    candidates.append(task)

                if not candidates:
                    break

                # Sort by priority and deadline
                candidates.sort(
                    key=lambda task: (
                        -task["priority"],
                        task.get("due_date") is None,
                        (
                            task["due_date"].date()
                            if isinstance(
                                task.get("due_date"),
                                datetime
                            )
                            else task.get("due_date")
                            or datetime.max.date()
                        ),
                        task["id"]
                    )
                )

                task = candidates[0]

                duration = min(
                    session_minutes,
                    remaining[task["id"]],
                    free_minutes,
                    max_daily_minutes - daily_minutes
                )

                if duration <= 0:
                    break

                session_end = cursor + timedelta(
                    minutes=duration
                )

                sessions.append({
                    "task_id": task["id"],
                    "title": task["title"],
                    "start_time": cursor,
                    "end_time": session_end,
                    "planned_minutes": duration,
                    "priority": task["priority"]
                })

                remaining[task["id"]] -= duration

                daily_minutes += duration

                # Automatically allocate a break
                cursor = session_end + timedelta(
                    minutes=break_minutes
                )

                next_allowed = cursor

    return {
        "sessions": sessions,

        "total_sessions": len(sessions),

        "total_minutes": sum(
            session["planned_minutes"]
            for session in sessions
        ),

        "unscheduled_minutes": sum(
            remaining.values()
        ),

        "remaining_tasks": [
            {
                "task_id": task["id"],
                "title": task["title"],
                "remaining_minutes": remaining[task["id"]]
            }
            for task in tasks
            if remaining[task["id"]] > 0
        ]
    }