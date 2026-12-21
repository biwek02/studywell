from datetime import datetime, date, time

from app.ai_engine.scheduler import generate_schedule


tasks = [
    {
        "id": 1,
        "title": "Calculus Exam",
        "priority": 95,
        "remaining_minutes": 120,
        "due_date": date(2027, 1, 6)
    },
    {
        "id": 2,
        "title": "Programming Homework",
        "priority": 65,
        "remaining_minutes": 90,
        "due_date": date(2027, 1, 8)
    }
]


availability = {
    0: [
        {
            "start": time(9, 0),
            "end": time(12, 0)
        }
    ],
    1: [
        {
            "start": time(9, 0),
            "end": time(12, 0)
        }
    ]
}


result = generate_schedule(
    tasks=tasks,
    availability=availability,
    start_date=date(2027, 1, 4),
    days=2,
    session_minutes=50,
    break_minutes=10,
    max_daily_minutes=240,
    now=datetime(2027, 1, 4, 8, 0)
)


print("===== SCHEDULER TEST =====")

for session in result["sessions"]:

    print(
        session["title"],
        session["start_time"],
        session["end_time"],
        session["planned_minutes"]
    )


assert result["total_minutes"] == 210

assert result["unscheduled_minutes"] == 0

assert result["sessions"][0]["task_id"] == 1

assert all(
    session["planned_minutes"] <= 50
    for session in result["sessions"]
)

for previous, following in zip(
    result["sessions"],
    result["sessions"][1:]
):

    assert (
        previous["end_time"]
        <= following["start_time"]
    )


print("Total sessions:", result["total_sessions"])
print("Total minutes:", result["total_minutes"])
print("Unscheduled:", result["unscheduled_minutes"])

print("\nALL SCHEDULER TESTS PASSED")