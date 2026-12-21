from datetime import datetime, timezone

from flask import Flask

from sqlalchemy.exc import IntegrityError

from app.extensions import db

from app.models import (

    Course,

    Topic,

    Quiz,

    QuizQuestion,

    QuizAttempt,

    QuizAnswer

)


# ============================================================
# TEMPORARY TEST APPLICATION
# ============================================================

def create_test_app():

    app = Flask(__name__)

    app.config.update(

        TESTING=True,

        SECRET_KEY="temporary-test-key",

        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",

        SQLALCHEMY_TRACK_MODIFICATIONS=False

    )

    db.init_app(app)

    return app


def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


# ============================================================
# RUN TESTS
# ============================================================

def run_tests():

    app = create_test_app()

    with app.app_context():

        db.create_all()

        print("\nStarting quiz database tests\n")

        # ----------------------------------------------------
        # TEST 1 — CREATE COURSE
        # ----------------------------------------------------

        course = Course(

            name="Data Structures",

            code="CSC223",

            credits=4,

            difficulty=4

        )

        db.session.add(course)

        db.session.commit()

        print("PASS: Course created")


        # ----------------------------------------------------
        # TEST 2 — CREATE LEARNING TOPIC
        # ----------------------------------------------------

        topic = Topic(

            course_id=course.id,

            title="Stacks and Queues",

            estimated_minutes=60,

            completed_minutes=60,

            completed=True

        )

        db.session.add(topic)

        db.session.commit()

        print("PASS: Learning topic created")


        # ----------------------------------------------------
        # TEST 3 — CREATE QUIZ
        # ----------------------------------------------------

        quiz = Quiz(

            topic_id=topic.id,

            title="Stacks and Queues Practice Quiz",

            total_questions=2,

            difficulty=2,

            passing_score=80

        )

        db.session.add(quiz)

        db.session.commit()

        assert quiz.id is not None

        assert quiz.is_required is False

        assert quiz.affects_reward is False

        assert quiz.best_score is None

        assert quiz.latest_score is None

        assert quiz.is_assessed is False

        print("PASS: Optional quiz created")


        # ----------------------------------------------------
        # TEST 4 — CREATE QUESTIONS
        # ----------------------------------------------------

        question_one = QuizQuestion(

            quiz_id=quiz.id,

            question_number=1,

            question_type="multiple_choice",

            question_text=(
                "Which data structure follows LIFO?"
            ),

            options=[

                "Stack",

                "Queue",

                "Graph",

                "Tree"

            ],

            correct_answer="Stack",

            concept="Stack",

            explanation=(
                "A stack follows Last In First Out."
            ),

            source_sentence=(
                "A stack follows the LIFO principle."
            ),

            difficulty=2

        )

        question_two = QuizQuestion(

            quiz_id=quiz.id,

            question_number=2,

            question_type="true_false",

            question_text=(
                "A queue follows FIFO."
            ),

            options=[

                "True",

                "False"

            ],

            correct_answer="True",

            concept="Queue",

            explanation=(
                "A queue follows First In First Out."
            ),

            source_sentence=(
                "A queue follows the FIFO principle."
            ),

            difficulty=1

        )

        db.session.add_all([

            question_one,

            question_two

        ])

        db.session.commit()

        assert len(quiz.questions) == 2

        print("PASS: Quiz questions created")


        # ----------------------------------------------------
        # TEST 5 — ANSWER SECURITY
        # ----------------------------------------------------

        public_data = question_one.to_public_dict()

        assert "correct_answer" not in public_data

        assert "explanation" not in public_data

        assert "concept" not in public_data

        assert "source_sentence" not in public_data

        review_data = question_one.to_review_dict()

        assert review_data["correct_answer"] == "Stack"

        print("PASS: Public answer protection")


        # ----------------------------------------------------
        # TEST 6 — SAVE QUIZ FOR LATER
        # ----------------------------------------------------

        quiz.status = "saved"

        quiz.saved_at = utc_now()

        db.session.commit()

        assert quiz.is_saved is True

        assert quiz.latest_score is None

        assert topic.completed is True

        print("PASS: Save for later")


        # ----------------------------------------------------
        # TEST 7 — SKIP WITHOUT PENALTY
        # ----------------------------------------------------

        quiz.status = "skipped"

        quiz.skipped_at = utc_now()

        db.session.commit()

        assert quiz.is_skipped is True

        assert quiz.is_assessed is False

        assert quiz.latest_score is None

        assert topic.completed is True

        assert topic.quiz_score is None

        print("PASS: Skip without academic penalty")


        # ----------------------------------------------------
        # TEST 8 — START FIRST ATTEMPT
        # ----------------------------------------------------

        quiz.status = "in_progress"

        attempt = QuizAttempt(

            quiz_id=quiz.id,

            attempt_number=1,

            total_questions=2,

            total_points=2.0

        )

        db.session.add(attempt)

        db.session.commit()

        assert attempt.score is None

        assert attempt.is_in_progress is True

        assert attempt.progress_percentage == 0

        print("PASS: First attempt started")


        # ----------------------------------------------------
        # TEST 9 — STORE STUDENT ANSWERS
        # ----------------------------------------------------

        answer_one = QuizAnswer(

            attempt_id=attempt.id,

            question_id=question_one.id,

            student_answer="Stack",

            is_correct=True,

            points_awarded=1.0,

            answered_at=utc_now(),

            evaluated_at=utc_now()

        )

        answer_two = QuizAnswer(

            attempt_id=attempt.id,

            question_id=question_two.id,

            student_answer="False",

            is_correct=False,

            points_awarded=0.0,

            answered_at=utc_now(),

            evaluated_at=utc_now()

        )

        db.session.add_all([

            answer_one,

            answer_two

        ])

        db.session.commit()

        assert len(attempt.answers) == 2

        assert attempt.answered_count == 2

        assert attempt.progress_percentage == 100

        assert answer_one.answer_status == "Correct"

        assert answer_two.answer_status == "Incorrect"

        print("PASS: Student answers stored")


        # ----------------------------------------------------
        # TEST 10 — COMPLETE FIRST ATTEMPT
        # ----------------------------------------------------

        attempt.status = "completed"

        attempt.correct_answers = 1

        attempt.incorrect_answers = 1

        attempt.unanswered_questions = 0

        attempt.earned_points = 1.0

        attempt.score = 50.0

        attempt.passed = False

        attempt.submitted_at = utc_now()

        attempt.time_spent_seconds = 120

        quiz.status = "completed"

        quiz.completed_at = utc_now()

        db.session.commit()

        assert quiz.latest_score == 50.0

        assert quiz.best_score == 50.0

        assert quiz.attempt_count == 1

        assert quiz.can_retake is True

        assert attempt.formatted_time == "02:00"

        print("PASS: First attempt completed")


        # ----------------------------------------------------
        # TEST 11 — RETAKE QUIZ
        # ----------------------------------------------------

        second_attempt = QuizAttempt(

            quiz_id=quiz.id,

            attempt_number=2,

            status="completed",

            total_questions=2,

            correct_answers=2,

            incorrect_answers=0,

            unanswered_questions=0,

            total_points=2.0,

            earned_points=2.0,

            score=100.0,

            passed=True,

            submitted_at=utc_now(),

            time_spent_seconds=90

        )

        db.session.add(second_attempt)

        db.session.flush()

        db.session.add_all([

            QuizAnswer(

                attempt_id=second_attempt.id,

                question_id=question_one.id,

                student_answer="Stack",

                is_correct=True,

                points_awarded=1.0,

                answered_at=utc_now(),

                evaluated_at=utc_now()

            ),

            QuizAnswer(

                attempt_id=second_attempt.id,

                question_id=question_two.id,

                student_answer="True",

                is_correct=True,

                points_awarded=1.0,

                answered_at=utc_now(),

                evaluated_at=utc_now()

            )

        ])

        db.session.commit()

        assert quiz.attempt_count == 2

        assert quiz.latest_score == 100.0

        assert quiz.best_score == 100.0

        assert quiz.average_score == 75.0

        assert quiz.performance_status == "Excellent"

        print("PASS: Quiz retake and score history")


        # ----------------------------------------------------
        # TEST 12 — DUPLICATE ANSWER PROTECTION
        # ----------------------------------------------------

        duplicate = QuizAnswer(

            attempt_id=attempt.id,

            question_id=question_one.id,

            student_answer="Queue"

        )

        db.session.add(duplicate)

        try:

            db.session.commit()

            raise AssertionError(
                "Duplicate answer was accepted."
            )

        except IntegrityError:

            db.session.rollback()

            print("PASS: Duplicate answer rejected")


        # ----------------------------------------------------
        # TEST 13 — INVALID SCORE PROTECTION
        # ----------------------------------------------------

        invalid_attempt = QuizAttempt(

            quiz_id=quiz.id,

            attempt_number=3,

            score=150.0

        )

        db.session.add(invalid_attempt)

        try:

            db.session.commit()

            raise AssertionError(
                "Invalid score was accepted."
            )

        except IntegrityError:

            db.session.rollback()

            print("PASS: Invalid score rejected")


        # ----------------------------------------------------
        # TEST 14 — ABANDONED ATTEMPTS
        # ----------------------------------------------------

        abandoned_attempt = QuizAttempt(

            quiz_id=quiz.id,

            attempt_number=3,

            total_questions=2,

            total_points=2.0,

            status="abandoned"

        )

        db.session.add(abandoned_attempt)

        db.session.commit()

        assert quiz.attempt_count == 2

        assert quiz.average_score == 75.0

        assert quiz.latest_score == 100.0

        print("PASS: Abandoned attempt excluded")


        # ----------------------------------------------------
        # TEST 15 — TOPIC COMPLETION PROTECTION
        # ----------------------------------------------------

        assert topic.completed is True

        assert topic.completed_minutes == 60

        assert quiz.affects_reward is False

        print("PASS: Study completion preserved")


        # ----------------------------------------------------
        # TEST 16 — RELATIONSHIP DELETION
        # Temporary in-memory database only
        # ----------------------------------------------------

        db.session.delete(quiz)

        db.session.commit()

        assert Quiz.query.count() == 0

        assert QuizQuestion.query.count() == 0

        assert QuizAttempt.query.count() == 0

        assert QuizAnswer.query.count() == 0

        assert Topic.query.count() == 1

        assert Course.query.count() == 1

        print("PASS: Quiz relationship cleanup")


        print("\n====================================")

        print("ALL QUIZ DATABASE TESTS PASSED")

        print("====================================\n")

        db.session.remove()


if __name__ == "__main__":

    run_tests()