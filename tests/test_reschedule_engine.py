from datetime import datetime, timedelta

from app.ai_engine.reschedule_engine import (
    detect_missed_sessions,
    calculate_unfinished_minutes,
    analyze_missed_sessions
)


def run_tests():

    now = datetime.now()

    sessions = [

        {
            "id": 1,
            "task_id": 101,
            "status": "pending",
            "planned_minutes": 50,
            "actual_minutes": 0,
            "end_time": now - timedelta(hours=2)
        },

        {
            "id": 2,
            "task_id": 102,
            "status": "completed",
            "planned_minutes": 45,
            "actual_minutes": 45,
            "end_time": now - timedelta(hours=1)
        },

        {
            "id": 3,
            "task_id": 103,
            "status": "pending",
            "planned_minutes": 30,
            "actual_minutes": 0,
            "end_time": now + timedelta(hours=2)
        },

        {
            "id": 4,
            "task_id": 101,
            "status": "pending",
            "planned_minutes": 25,
            "actual_minutes": 0,
            "end_time": now - timedelta(minutes=30)
        },

        {
            "id": 5,
            "task_id": 104,
            "status": "paused",
            "planned_minutes": 50,
            "actual_minutes": 20,
            "end_time": now - timedelta(minutes=10)
        }

    ]

    missed = detect_missed_sessions(
        sessions,
        now
    )

    assert len(missed) == 2

    print("PASS: Missed sessions detected")

    assert calculate_unfinished_minutes(
        sessions[0]
    ) == 50

    print("PASS: Unfinished workload calculated")

    result = analyze_missed_sessions(
        sessions,
        now
    )

    assert result["requires_rescheduling"] is True

    print("PASS: Rescheduling requirement detected")

    assert result["total_missed_sessions"] == 2

    assert result["total_unfinished_minutes"] == 75

    print("PASS: Total missed study minutes calculated")

    assert len(result["affected_tasks"]) == 1

    print("PASS: Duplicate task workload grouped")

    assert 2 not in result["missed_session_ids"]

    print("PASS: Completed sessions protected")

    assert 3 not in result["missed_session_ids"]

    print("PASS: Future sessions not marked missed")

    assert 5 not in result["missed_session_ids"]

    print("PASS: Paused sessions protected")

    print("\n==============================")
    print("RESCHEDULING ANALYSIS")
    print("==============================")

    print(
        "Missed sessions:",
        result["total_missed_sessions"]
    )

    print(
        "Unfinished minutes:",
        result["total_unfinished_minutes"]
    )

    print(
        "Affected tasks:",
        result["affected_tasks"]
    )

    print("\nALL RESCHEDULING TESTS PASSED")


if __name__ == "__main__":

    run_tests()