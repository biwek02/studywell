from datetime import datetime, timezone

from flask import Flask

from app.extensions import db

from app.models import (

    Course,

    Topic,

    Quiz,

    QuizQuestion,

    QuizAttempt,

    QuizAnswer

)

from app.services.material_service import (

    add_manual_material

)

from app.services.quiz_service import (

    create_quiz_for_topic,

    get_quiz,

    get_all_quizzes,

    get_topic_quizzes,

    save_quiz_for_later,

    skip_quiz,

    start_quiz_attempt,

    resume_quiz_attempt,

    save_student_answer,

    get_attempt_data,

    abandon_quiz_attempt,

    retake_quiz,

    get_quiz_history,

    get_quiz_statistics,

    archive_quiz,

    restore_quiz

)


# ============================================================
# SAMPLE STUDY MATERIAL
# ============================================================

SAMPLE_CONTENT = """

A stack is a data structure that follows
the Last In First Out principle.

A queue is a data structure that follows
the First In First Out principle.

A linked list is a linear data structure
containing a collection of connected nodes.

An array is a collection of elements
stored in contiguous memory locations.

A binary tree is a hierarchical data structure
where each node has at most two children.

A graph is a collection of vertices
connected by edges.

An algorithm is a finite sequence of
instructions for solving a problem.

A database is an organized collection
of structured information.

A hash table is a data structure that
associates keys with values.

Recursion is a programming technique
where a function calls itself.

"""


# ============================================================
# CREATE TEMPORARY APPLICATION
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


# ============================================================
# EXPECTED ERROR HELPER
# ============================================================

def expect_value_error(function, *args):

    try:

        function(*args)

    except ValueError:

        return

    raise AssertionError(
        "Expected ValueError was not raised."
    )


# ============================================================
# RUN INTEGRATION TESTS
# ============================================================

def run_tests():

    app = create_test_app()

    with app.app_context():

        db.create_all()

        print("\nStarting quiz service tests\n")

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
        # TEST 2 — CREATE TOPIC
        # ----------------------------------------------------

        topic = Topic(

            course_id=course.id,

            title="Data Structures",

            estimated_minutes=60,

            completed_minutes=60,

            completed=True

        )

        db.session.add(topic)

        db.session.commit()

        print("PASS: Topic created")


        # ----------------------------------------------------
        # TEST 3 — ADD LEARNING MATERIAL
        # ----------------------------------------------------

        material = add_manual_material(

            topic_id=topic.id,

            title="Data Structures Notes",

            text=SAMPLE_CONTENT

        )

        assert material.id is not None

        print("PASS: Study material created")


        # ----------------------------------------------------
        # TEST 4 — GENERATE QUIZ
        # ----------------------------------------------------

        quiz = create_quiz_for_topic(

            topic_id=topic.id,

            question_count=5,

            seed=42

        )

        assert quiz.id is not None

        assert quiz.total_questions == 5

        assert len(quiz.questions) == 5

        assert quiz.status == "available"

        assert material.id in quiz.source_material_ids

        print("PASS: NLP quiz generated and stored")


        # ----------------------------------------------------
        # TEST 5 — RETRIEVE QUIZ
        # ----------------------------------------------------

        retrieved = get_quiz(
            quiz.id
        )

        assert retrieved.id == quiz.id

        assert len(get_all_quizzes()) == 1

        assert len(
            get_topic_quizzes(topic.id)
        ) == 1

        print("PASS: Quiz retrieval")


        # ----------------------------------------------------
        # TEST 6 — SAVE FOR LATER
        # ----------------------------------------------------

        saved = save_quiz_for_later(
            quiz.id
        )

        assert saved.status == "saved"

        assert saved.saved_at is not None

        print("PASS: Quiz saved for later")


        # ----------------------------------------------------
        # TEST 7 — SKIP WITHOUT PENALTY
        # ----------------------------------------------------

        skipped = skip_quiz(
            quiz.id
        )

        assert skipped.status == "skipped"

        assert skipped.latest_score is None

        assert topic.completed is True

        assert topic.quiz_score is None

        assert topic.completed_minutes == 60

        assert skipped.affects_reward is False

        print("PASS: Optional quiz skipped safely")


        # ----------------------------------------------------
        # TEST 8 — START ATTEMPT
        # ----------------------------------------------------

        attempt = start_quiz_attempt(
            quiz.id
        )

        assert attempt.status == "in_progress"

        assert attempt.attempt_number == 1

        assert attempt.total_questions == 5

        assert attempt.score is None

        print("PASS: Quiz attempt started")


        # ----------------------------------------------------
        # TEST 9 — PREVENT DUPLICATE ATTEMPT
        # ----------------------------------------------------

        repeated_attempt = start_quiz_attempt(
            quiz.id
        )

        assert repeated_attempt.id == attempt.id

        assert QuizAttempt.query.count() == 1

        print("PASS: Duplicate attempt prevented")


        # ----------------------------------------------------
        # TEST 10 — SAVE ANSWER
        # ----------------------------------------------------

        first_question = quiz.questions[0]

        answer = save_student_answer(

            attempt.id,

            first_question.id,

            first_question.correct_answer

        )

        assert answer.student_answer == (
            first_question.correct_answer
        )

        assert answer.is_correct is None

        assert answer.is_evaluated is False

        print("PASS: Student answer saved")


        # ----------------------------------------------------
        # TEST 11 — CHANGE EXISTING ANSWER
        # ----------------------------------------------------

        if first_question.options:

            new_answer = next(

                option

                for option in first_question.options

                if option != first_question.correct_answer

            )

        else:

            new_answer = "Alternative answer"

        updated_answer = save_student_answer(

            attempt.id,

            first_question.id,

            new_answer

        )

        assert updated_answer.id == answer.id

        assert updated_answer.student_answer == new_answer

        assert QuizAnswer.query.count() == 1

        print("PASS: Existing answer updated")


        # ----------------------------------------------------
        # TEST 12 — SAVE ADDITIONAL ANSWERS
        # ----------------------------------------------------

        for question in quiz.questions[1:3]:

            save_student_answer(

                attempt.id,

                question.id,

                question.correct_answer

            )

        assert attempt.answered_count == 3

        assert attempt.progress_percentage == 60

        assert attempt.unanswered_questions == 2

        print("PASS: Quiz progress calculated")


        # ----------------------------------------------------
        # TEST 13 — RESUME QUIZ
        # ----------------------------------------------------

        resumed = resume_quiz_attempt(
            quiz.id
        )

        assert resumed.id == attempt.id

        assert resumed.answered_count == 3

        print("PASS: Unfinished quiz resumed")


        # ----------------------------------------------------
        # TEST 14 — ANSWER SECURITY
        # ----------------------------------------------------

        public_data = get_attempt_data(
            attempt.id
        )

        assert public_data["answered_questions"] == 3

        assert public_data["total_questions"] == 5

        assert public_data["progress_percentage"] == 60

        for question in public_data["questions"]:

            assert "correct_answer" not in question

            assert "explanation" not in question

            assert "source_sentence" not in question

            assert "concept" not in question

        print("PASS: Correct answers protected")


        # ----------------------------------------------------
        # TEST 15 — INVALID ANSWER OPTION
        # ----------------------------------------------------

        choice_question = next(

            question

            for question in quiz.questions

            if question.options

        )

        expect_value_error(

            save_student_answer,

            attempt.id,

            choice_question.id,

            "INVALID_OPTION_999"

        )

        print("PASS: Invalid option rejected")


        # ----------------------------------------------------
        # TEST 16 — CROSS-QUIZ ANSWER PROTECTION
        # ----------------------------------------------------

        other_quiz = create_quiz_for_topic(

            topic_id=topic.id,

            question_count=3,

            seed=100

        )

        other_question = other_quiz.questions[0]

        expect_value_error(

            save_student_answer,

            attempt.id,

            other_question.id,

            other_question.correct_answer

        )

        print("PASS: Cross-quiz answer rejected")


        # ----------------------------------------------------
        # TEST 17 — ACTIVE QUIZ ARCHIVE PROTECTION
        # ----------------------------------------------------

        expect_value_error(

            archive_quiz,

            quiz.id

        )

        print("PASS: Active quiz archive prevented")


        # ----------------------------------------------------
        # TEST 18 — ABANDON ATTEMPT
        # ----------------------------------------------------

        abandoned = abandon_quiz_attempt(
            attempt.id
        )

        assert abandoned.status == "abandoned"

        assert abandoned.score is None

        assert quiz.status == "saved"

        assert quiz.attempt_count == 0

        print("PASS: Attempt abandoned without penalty")


        # ----------------------------------------------------
        # TEST 19 — STATISTICS WITHOUT COMPLETED QUIZZES
        # ----------------------------------------------------

        statistics = get_quiz_statistics()

        assert statistics["total_quizzes"] == 2

        assert statistics["total_attempts"] == 0

        assert statistics["average_score"] is None

        assert statistics["pass_rate"] is None

        print("PASS: Unassessed quizzes excluded")


        # ----------------------------------------------------
        # TEST 20 — NEW ATTEMPT AFTER ABANDONMENT
        # ----------------------------------------------------

        second_attempt = start_quiz_attempt(
            quiz.id
        )

        assert second_attempt.attempt_number == 2

        assert second_attempt.answered_count == 0

        print("PASS: Fresh attempt created")


        # ----------------------------------------------------
        # TEST 21 — SIMULATE COMPLETED QUIZ
        # Automatic grading will be added in Step 25
        # ----------------------------------------------------

        now = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        second_attempt.status = "completed"

        second_attempt.correct_answers = 4

        second_attempt.incorrect_answers = 1

        second_attempt.unanswered_questions = 0

        second_attempt.earned_points = 4.0

        second_attempt.score = 80.0

        second_attempt.passed = True

        second_attempt.submitted_at = now

        second_attempt.time_spent_seconds = 180

        quiz.status = "completed"

        quiz.completed_at = now

        db.session.commit()

        assert quiz.latest_score == 80.0

        assert quiz.best_score == 80.0

        print("PASS: Simulated result stored")


        # ----------------------------------------------------
        # TEST 22 — COMPLETED ANSWER PROTECTION
        # ----------------------------------------------------

        expect_value_error(

            save_student_answer,

            second_attempt.id,

            first_question.id,

            first_question.correct_answer

        )

        print("PASS: Completed attempt protected")


        # ----------------------------------------------------
        # TEST 23 — RETAKE QUIZ
        # ----------------------------------------------------

        third_attempt = retake_quiz(
            quiz.id
        )

        assert third_attempt.attempt_number == 3

        assert third_attempt.id != second_attempt.id

        assert quiz.best_score == 80.0

        print("PASS: Quiz retake created")


        # ----------------------------------------------------
        # TEST 24 — QUIZ HISTORY
        # ----------------------------------------------------

        history = get_quiz_history(
            quiz.id
        )

        assert len(history) == 1

        assert history[0].score == 80.0

        print("PASS: Quiz history preserved")


        # ----------------------------------------------------
        # TEST 25 — PERFORMANCE STATISTICS
        # ----------------------------------------------------

        statistics = get_quiz_statistics(
            topic.id
        )

        assert statistics["average_score"] == 80.0

        assert statistics["highest_score"] == 80.0

        assert statistics["total_attempts"] == 1

        assert statistics["pass_rate"] == 100.0

        assert statistics["total_quiz_minutes"] == 3.0

        print("PASS: Performance statistics calculated")


        # ----------------------------------------------------
        # TEST 26 — ARCHIVE AND RESTORE
        # ----------------------------------------------------

        abandon_quiz_attempt(
            third_attempt.id
        )

        archived = archive_quiz(
            quiz.id
        )

        assert archived.status == "archived"

        assert len(get_all_quizzes()) == 1

        assert len(

            get_all_quizzes(
                include_archived=True
            )

        ) == 2

        restored = restore_quiz(
            quiz.id
        )

        assert restored.status == "completed"

        assert restored.best_score == 80.0

        print("PASS: Archive and restore successful")


        # ----------------------------------------------------
        # TEST 27 — STUDY COMPLETION PRESERVED
        # ----------------------------------------------------

        assert topic.completed is True

        assert topic.completed_minutes == 60

        assert quiz.is_required is False

        assert quiz.affects_reward is False

        print("PASS: Study completion preserved")


        print("\n====================================")

        print("ALL QUIZ SERVICE TESTS PASSED")

        print("====================================\n")

        db.session.remove()


if __name__ == "__main__":

    run_tests()