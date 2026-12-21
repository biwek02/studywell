from datetime import date, timedelta

from app.ai_engine.priority_engine import (
    calculate_priority
)


today = date(2027, 1, 20)


exam = calculate_priority(
    task_type="exam",
    due_date=today + timedelta(days=2),
    difficulty=5,
    estimated_minutes=240,
    completed_minutes=0,
    today=today
)


homework = calculate_priority(
    task_type="homework",
    due_date=today + timedelta(days=5),
    difficulty=3,
    estimated_minutes=60,
    completed_minutes=0,
    today=today
)


reading = calculate_priority(
    task_type="reading",
    due_date=today + timedelta(days=20),
    difficulty=2,
    estimated_minutes=30,
    completed_minutes=0,
    today=today
)


completed = calculate_priority(
    task_type="exam",
    due_date=today,
    completed=True,
    today=today
)


print("===== PRIORITY ENGINE TEST =====")

print("Exam:", exam)
print("Homework:", homework)
print("Reading:", reading)
print("Completed:", completed)

assert exam["score"] == 94

assert homework["score"] == 62

assert reading["score"] == 33.5

assert exam["score"] > homework["score"]

assert homework["score"] > reading["score"]

assert exam["level"] == "Critical"

assert completed["score"] == 0

assert completed["level"] == "Completed"

print("\nALL PRIORITY ENGINE TESTS PASSED")