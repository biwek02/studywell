from datetime import datetime, timedelta

from flask import Flask

from app.extensions import db

from app.models import (
    Course,
    Task,
    StudySession,
    FocusSession
)

from app.services.session_service import (
    utc_now,
    start_session,
    pause_session,
    resume_session,
    complete_session,
    get_session_progress
)

from app.routes.sessions import sessions_bp


def run_tests():

    app = Flask(__name__)

    app.config.update(
        TESTING=True,
        SECRET_KEY="temporary-test-key",
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        SQLALCHEMY_TRACK_MODIFICATIONS=False
    )

    db.init_app(app)

    app.register_blueprint(sessions_bp)

    with app.app_context():

        db.create_all()

        # Create temporary academic course.

        course = Course(
            name="Test Calculus II",
            code="TEST264",
            credits=4,
            difficulty=3
        )

        db.session.add(course)
        db.session.flush()

        # Create temporary academic task.

        task = Task(
            course_id=course.id,
            title="Power Series",
            task_type="study",
            estimated_minutes=5,
            completed_minutes=0,
            confirmed=True,
            completed=False,
            source="manual"
        )

        db.session.add(task)
        db.session.flush()

        # Create a five-minute study session.

        session = StudySession(
            task_id=task.id,
            start_time=datetime.now(),
            end_time=datetime.now() + timedelta(minutes=5),
            planned_minutes=5,
            actual_minutes=0,
            status="pending"
        )

        db.session.add(session)
        db.session.commit()

        session_id = session.id

        client = app.test_client()

        # TEST 1: Start session.

        focus = start_session(session)

        assert session.status == "in_progress"

        print("PASS: Session started")

        # TEST 2: Prevent premature completion.

        response = client.post(
            f"/sessions/{session_id}/complete"
        )

        assert response.status_code == 400
        assert session.status == "in_progress"

        print("PASS: Early completion rejected")

        # TEST 3: Simulate two minutes of study.

        focus.started_at = utc_now() - timedelta(minutes=2)

        db.session.commit()

        pause_session(session)

        assert session.status == "paused"
        assert focus.focused_seconds >= 120

        print("PASS: Session paused")

        # TEST 4: Verify paused progress.

        progress = get_session_progress(session)

        assert progress["focused_seconds"] >= 120

        print("PASS: Paused progress preserved")

        # TEST 5: Resume session.

        resume_session(session)

        assert session.status == "in_progress"

        print("PASS: Session resumed")

        # TEST 6: Simulate remaining study time.

        focus.started_at = utc_now() - timedelta(minutes=3)

        db.session.commit()

        progress = get_session_progress(session)

        assert progress["remaining_seconds"] == 0

        print("PASS: Required study duration reached")

        # TEST 7: Automatic completion endpoint.

        response = client.post(
            f"/sessions/{session_id}/complete"
        )

        assert response.status_code == 200
        assert response.get_json()["success"] is True

        assert session.status == "completed"

        print("PASS: Automatic completion endpoint")

        # TEST 8: Verify academic progress.

        assert session.actual_minutes == 5
        assert task.completed_minutes == 5
        assert task.completed is True
        assert focus.completed is True

        print("PASS: Academic progress updated")
        print("PASS: Academic study target completed")

        # TEST 9: Prevent duplicate progress.

        response = client.post(
            f"/sessions/{session_id}/complete"
        )

        assert response.status_code == 200
        assert task.completed_minutes == 5

        print("PASS: Duplicate completion prevented")

        print("\n==============================")
        print("FINAL SESSION REPORT")
        print("==============================")

        print("Topic:", task.title)
        print("Planned minutes:", session.planned_minutes)
        print("Actual minutes:", session.actual_minutes)
        print("Session status:", session.status)
        print("Task completed:", task.completed)
        print("Remaining minutes:", task.remaining_minutes)

        print("\nALL SESSION TESTS PASSED")


if __name__ == "__main__":
    run_tests()