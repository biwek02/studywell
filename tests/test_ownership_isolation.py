from datetime import datetime, timedelta
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from flask_login import login_user

from config import Config

from app import create_app

from app.extensions import db

from app.auth.models import User

from app.auth.service import create_user

from app.models import (
    Course,
    Task,
    Topic,
    Syllabus,
    Availability,
    StudyMaterial,
    StudySession,
    FocusSession,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    QuizAnswer,
    Reward,
    RewardHistory
)

from app.rewards.models import RewardPreference

from app.ownership.service import owned_query


class TestOwnershipIsolation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.temp_directory = tempfile.TemporaryDirectory()

        cls.addClassCleanup(
            cls.temp_directory.cleanup
        )

        root = Path(cls.temp_directory.name)

        test_db = root / "test_study.db"
        test_uri = (
            "sqlite:///" + test_db.as_posix()
        )

        # Start a separate application using an isolated database.

        with patch.object(Config, "SECRET_KEY", "isolated-test"), patch.object(
            Config,
            "SQLALCHEMY_DATABASE_URI",
            test_uri
        ), patch.object(
            Config,
            "UPLOAD_FOLDER",
            str(root / "uploads")
        ):

            cls.app = create_app()

        cls.app.config["TESTING"] = True

        with cls.app.app_context():

            actual_db = Path(
                db.engine.url.database
            ).resolve()

            if actual_db != test_db.resolve():

                raise RuntimeError(
                    "Unsafe test database configuration."
                )

            owner = create_user("owner", "First Student", uuid4().hex)
            course = Course(name="Calculus", code="CAL", owner_id=owner.id)
            db.session.add(course)
            db.session.flush()
            task = Task(course_id=course.id, title="Series", confirmed=True)
            topic = Topic(course_id=course.id, title="Series")
            db.session.add_all([task, topic, Syllabus(course_id=course.id, filename="demo.pdf")])
            db.session.flush()
            start = datetime.now()
            quiz = Quiz(topic_id=topic.id, title="Practice")
            db.session.add_all([quiz, StudySession(task_id=task.id, start_time=start,
                end_time=start + timedelta(minutes=25), planned_minutes=25)])
            db.session.flush()
            db.session.add(QuizAttempt(quiz_id=quiz.id, attempt_number=1))
            db.session.commit()

            cls.owner_id = owner.id

            cls.owner_courses = [
                course.id
                for course in Course.query.filter_by(
                    owner_id=owner.id
                ).all()
            ]

            # Create a second account in the temporary copy.

            second_user = create_user(

                "test_" + uuid4().hex[:12],

                "Second Test Student",

                "StudyAI-Test-Password-2027!"

            )

            cls.second_user_id = second_user.id

    @classmethod
    def tearDownClass(cls):

        with cls.app.app_context():

            db.session.remove()

            db.engine.dispose()

    def test_original_owner_has_courses(self):

        with self.app.test_request_context():

            login_user(
                db.session.get(User, self.owner_id)
            )

            courses = owned_query(Course).all()

            self.assertGreater(
                len(courses),
                0
            )

            self.assertTrue(

                all(
                    course.owner_id == self.owner_id
                    for course in courses
                )

            )

    def test_second_user_has_no_original_data(self):

        models = [

            Course,

            Task,

            Topic,

            Syllabus,

            Availability,

            StudyMaterial,

            StudySession,

            FocusSession,

            Quiz,

            QuizAttempt,

            QuizQuestion,

            QuizAnswer,

            Reward,

            RewardHistory,

            RewardPreference

        ]

        with self.app.test_request_context():

            login_user(
                db.session.get(
                    User,
                    self.second_user_id
                )
            )

            for model in models:

                with self.subTest(
                    model=model.__name__
                ):

                    self.assertEqual(
                        owned_query(model).count(),
                        0
                    )

    def test_second_user_cannot_access_owner_courses(self):

        with self.app.test_request_context():

            login_user(
                db.session.get(
                    User,
                    self.second_user_id
                )
            )

            for course_id in self.owner_courses:

                course = owned_query(Course).filter_by(
                    id=course_id
                ).first()

                self.assertIsNone(course)

    def test_second_user_dashboard(self):

        client = self.app.test_client()

        with client.session_transaction() as session:

            session["_user_id"] = str(
                self.second_user_id
            )

            session["_fresh"] = True

        response = client.get("/")

        self.assertEqual(
            response.status_code,
            200
        )

    def test_second_user_analytics(self):

        client = self.app.test_client()

        with client.session_transaction() as session:

            session["_user_id"] = str(
                self.second_user_id
            )

            session["_fresh"] = True

        response = client.get("/analytics/api")

        self.assertEqual(
            response.status_code,
            200
        )

        data = response.get_json()

        self.assertEqual(
            data["total_courses"],
            0
        )

        self.assertEqual(
            data["total_tasks"],
            0
        )

        self.assertEqual(
            data["total_sessions"],
            0
        )

        self.assertEqual(
            data["total_quiz_attempts"],
            0
        )

    def _client_as(self, user_id):

        client = self.app.test_client()

        with client.session_transaction() as session:
            session["_user_id"] = str(user_id)
            session["_fresh"] = True

        return client

    def _owner_record_id(self, model):

        with self.app.test_request_context():

            login_user(
                db.session.get(User, self.owner_id)
            )

            record = owned_query(model).first()

            if record is None:
                self.skipTest(
                    f"No {model.__name__} records available."
                )

            return record.id

    def _assert_read_isolated(self, url):

        owner_client = self._client_as(self.owner_id)
        second_client = self._client_as(self.second_user_id)

        owner_response = owner_client.get(url)

        self.assertEqual(
            owner_response.status_code, 200,
            f"Owner cannot access {url}."
        )

        response = second_client.get(url)

        self.assertIn(
            response.status_code, [403, 404],
            f"Cross-account access not blocked: {url}."
        )

    def test_cross_account_course_edit_blocked(self):

        course_id = self._owner_record_id(Course)

        self._assert_read_isolated(
            f"/courses/{course_id}/edit"
        )

    def test_cross_account_course_delete_blocked(self):

        course_id = self._owner_record_id(Course)
        client = self._client_as(self.second_user_id)

        url = f"/courses/{course_id}/delete"

        # Verify this is a real POST endpoint before testing denial.
        endpoint, _ = self.app.url_map.bind("localhost").match(
            url, method="POST"
        )

        self.assertEqual(endpoint, "courses.delete")

        # Disable CSRF only for this request on an isolated database.
        with patch.dict(
            self.app.config,
            {"WTF_CSRF_ENABLED": False}
        ):
            response = client.post(url)

        # Check that the original course was not deleted or reassigned.
        with self.app.app_context():

            course = db.session.get(Course, course_id)

            self.assertIsNotNone(course)
            self.assertEqual(course.owner_id, self.owner_id)

        self.assertIn(response.status_code, [403, 404])

    def test_cross_account_syllabus_access_blocked(self):

        syllabus_id = self._owner_record_id(Syllabus)

        self._assert_read_isolated(
            f"/syllabus/{syllabus_id}"
        )

    def test_cross_account_study_session_access_blocked(self):

        session_id = self._owner_record_id(StudySession)

        self._assert_read_isolated(
            f"/sessions/{session_id}"
        )

        self._assert_read_isolated(
            f"/sessions/{session_id}/progress"
        )

    def test_cross_account_quiz_access_blocked(self):

        quiz_id = self._owner_record_id(Quiz)

        self._assert_read_isolated(
            f"/quizzes/{quiz_id}"
        )


    def test_cross_account_quiz_submission_blocked(self):

        from app.services.quiz_submission_service import (
            submit_quiz_attempt
        )

        attempt_id = self._owner_record_id(
            QuizAttempt
        )

        with self.app.test_request_context():

            login_user(
                db.session.get(
                    User,
                    self.second_user_id
                )
            )

            with self.assertRaisesRegex(
                ValueError,
                "Quiz attempt not found"
            ):

                submit_quiz_attempt(attempt_id)


    def test_cross_account_reward_access_blocked(self):

        from app.rewards.service import create_reward

        session_id = self._owner_record_id(
            StudySession
        )

        # Create a reward belonging to Student B.

        with self.app.test_request_context():

            login_user(
                db.session.get(
                    User,
                    self.second_user_id
                )
            )

            reward = create_reward(
                name="Security Test Reward",
                reward_type="custom",
                url=f"https://example.com/{uuid4().hex}"
            )

            reward_id = reward.id

        try:

            owner_client = self._client_as(
                self.owner_id
            )

            second_client = self._client_as(
                self.second_user_id
            )

            url = (
                f"/rewards/session/{session_id}"
                f"/open/{reward_id}"
            )

            with patch.dict(
                self.app.config,
                {"WTF_CSRF_ENABLED": False}
            ):

                # Student B cannot use Student A's session.

                response = second_client.post(url)

                self.assertIn(
                    response.status_code,
                    [403, 404]
                )

                # Student A cannot use Student B's reward.

                response = owner_client.post(url)

                self.assertIn(
                    response.status_code,
                    [403, 404]
                )

        finally:

            # Remove the reward from the temporary test database.

            with self.app.app_context():

                reward = db.session.get(
                    RewardPreference,
                    reward_id
                )

                if reward is not None:

                    db.session.delete(reward)
                    db.session.commit()


    def test_cross_account_quiz_write_endpoints_blocked(self):

        attempt_id = self._owner_record_id(
            QuizAttempt
        )

        client = self._client_as(
            self.second_user_id
        )

        endpoints = [

            f"/quizzes/attempt/{attempt_id}/submit",

            f"/quizzes/attempt/{attempt_id}/answer",

            f"/quizzes/attempt/{attempt_id}/abandon",

            f"/quizzes/attempt/{attempt_id}/revision"

        ]

        with patch.dict(
            self.app.config,
            {"WTF_CSRF_ENABLED": False}
        ):

            for url in endpoints:

                with self.subTest(endpoint=url):

                    response = client.post(
                        url,
                        json={}
                    )

                    self.assertIn(
                        response.status_code,
                        [403, 404],
                        f"Unauthorized access to {url}"
                    )


    def test_cross_account_quiz_read_endpoints_blocked(self):

        attempt_id = self._owner_record_id(
            QuizAttempt
        )

        client = self._client_as(
            self.second_user_id
        )

        endpoints = [

            f"/quizzes/attempt/{attempt_id}",

            f"/quizzes/attempt/{attempt_id}/results",

            f"/quizzes/api/attempt/{attempt_id}"

        ]

        for url in endpoints:

            with self.subTest(endpoint=url):

                response = client.get(url)

                self.assertIn(
                    response.status_code,
                    [403, 404],
                    f"Unauthorized access to {url}"
                )

if __name__ == "__main__":

    unittest.main(verbosity=2)
