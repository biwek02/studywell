from datetime import datetime, timezone

from app.extensions import db
from app.ownership.service import owned_query

from app.models import (
    QuizAttempt,
    QuizQuestion,
    QuizAnswer
)

from app.ai_engine.quiz_evaluator import (
    normalize_answer
)

from app.ai_engine.quiz_scoring import (
    evaluate_quiz
)


def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


def normalize_datetime(value):

    if value is None:

        return None

    if value.tzinfo is not None:

        return value.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    return value


def submit_quiz_attempt(attempt_id):

    try:

        # Retrieve the quiz attempt.

        attempt = owned_query(QuizAttempt).filter_by(id=attempt_id).first()

        if attempt is None:

            raise ValueError(
                "Quiz attempt not found."
            )

        # Prevent repeated submission.

        if attempt.status == "completed":

            return attempt

        if attempt.status != "in_progress":

            raise ValueError(
                "Only active quiz attempts can be submitted."
            )

        quiz = attempt.quiz

        if quiz is None:

            raise ValueError(
                "Quiz not found."
            )

        if quiz.status == "archived":

            raise ValueError(
                "Archived quizzes cannot be submitted."
            )

        # Acquire a write lock without prematurely completing the attempt.
        # The completed-attempt constraint requires grading results.
        # Keep the status active until all final results are ready.

        updated = owned_query(QuizAttempt).filter_by(

            id=attempt_id,

            status="in_progress"

        ).update(

            {"status": "in_progress"},

            synchronize_session=False

        )

        if updated != 1:

            db.session.rollback()

            existing = owned_query(QuizAttempt).filter_by(id=attempt_id).first()

            if existing and existing.status == "completed":

                return existing

            raise ValueError(
                "This quiz attempt is no longer active."
            )

        db.session.refresh(attempt)

        # Retrieve questions from the server.

        questions = owned_query(QuizQuestion).filter_by(

            quiz_id=quiz.id

        ).order_by(

            QuizQuestion.question_number

        ).all()

        if not questions:

            raise ValueError(
                "This quiz does not contain any questions."
            )

        # Retrieve the student's saved answers.

        saved_answers = owned_query(QuizAnswer).filter_by(

            attempt_id=attempt.id

        ).all()

        answer_map = {}

        valid_question_ids = {

            question.id

            for question in questions

        }

        for answer in saved_answers:

            if answer.question_id not in valid_question_ids:

                raise ValueError(
                    "Answer does not belong to this quiz."
                )

            if answer.question_id in answer_map:

                raise ValueError(
                    "Duplicate saved answer detected."
                )

            answer_map[answer.question_id] = answer

        # Prepare complete evaluation data.

        evaluation_questions = []

        for question in questions:

            saved_answer = answer_map.get(
                question.id
            )

            student_answer = (

                saved_answer.student_answer

                if saved_answer is not None

                else None

            )

            evaluation_questions.append({

                "id": question.id,

                "question_number": question.question_number,

                "question_type": question.question_type,

                "question_text": question.question_text,

                "correct_answer": question.correct_answer,

                "student_answer": student_answer,

                "points": question.points,

                "explanation": question.explanation,

                "concept": question.concept,

                "case_sensitive": True

            })

        # Run the existing scoring engine.

        evaluation = evaluate_quiz(

            evaluation_questions,

            passing_score=(

                quiz.passing_score

                if quiz.passing_score is not None

                else 70

            )

        )

        evaluated_at = utc_now()

        # Store individual answer evaluations.

        for result in evaluation["question_results"]:

            answer = answer_map.get(
                result["question_id"]
            )

            # Unanswered questions without an answer record
            # remain unanswered. No artificial answer is created.

            if answer is None:

                continue

            answer.is_correct = result["is_correct"]

            answer.points_awarded = result["earned_points"]

            answer.feedback = result["feedback"]

            answer.normalized_answer = normalize_answer(

                answer.student_answer,

                case_sensitive=(

                    result["question_type"] != "true_false"

                )

            )

            answer.evaluation_method = "exact_match"

            answer.evaluated_at = evaluated_at

        # Update the quiz attempt's final results.

        attempt.total_questions = evaluation[
            "total_questions"
        ]

        attempt.correct_answers = evaluation[
            "correct_count"
        ]

        attempt.incorrect_answers = evaluation[
            "incorrect_count"
        ]

        attempt.unanswered_questions = evaluation[
            "unanswered_count"
        ]

        attempt.total_points = evaluation[
            "total_points"
        ]

        attempt.earned_points = evaluation[
            "earned_points"
        ]

        attempt.score = evaluation[
            "score"
        ]

        attempt.passed = evaluation[
            "passed"
        ]

        attempt.status = "completed"

        attempt.submitted_at = evaluated_at

        # Calculate time spent on this attempt.

        started_at = normalize_datetime(
            attempt.started_at
        )

        if started_at is not None:

            attempt.time_spent_seconds = max(

                0,

                int(

                    (evaluated_at - started_at)

                    .total_seconds()

                )

            )

        else:

            attempt.time_spent_seconds = 0

        # Update quiz completion status.

        quiz.status = "completed"

        quiz.completed_at = evaluated_at

        quiz.updated_at = evaluated_at

        # Save all grading results together.

        db.session.commit()

        return attempt

    except Exception:

        db.session.rollback()

        raise


def get_quiz_results(attempt_id):

    attempt = owned_query(QuizAttempt).filter_by(id=attempt_id).first()

    if attempt is None:

        raise ValueError(
            "Quiz attempt not found."
        )

    if attempt.status != "completed":

        raise ValueError(
            "Quiz must be submitted before viewing results."
        )

    quiz = attempt.quiz

    questions = owned_query(QuizQuestion).filter_by(

        quiz_id=quiz.id

    ).order_by(

        QuizQuestion.question_number

    ).all()

    answers = owned_query(QuizAnswer).filter_by(

        attempt_id=attempt.id

    ).all()

    answer_map = {

        answer.question_id: answer

        for answer in answers

    }

    question_results = []

    for question in questions:

        answer = answer_map.get(
            question.id
        )

        student_answer = (

            answer.student_answer

            if answer is not None

            else None

        )

        answered = bool(
            normalize_answer(student_answer)
        )

        question_results.append({

            "question_id": question.id,

            "question_number": question.question_number,

            "question_type": question.question_type,

            "question_text": question.question_text,

            "student_answer": student_answer,

            "correct_answer": question.correct_answer,

            "is_answered": answered,

            "is_correct": (

                bool(answer.is_correct)

                if answer is not None

                else False

            ),

            "earned_points": (

                answer.points_awarded or 0

                if answer is not None

                else 0

            ),

            "max_points": question.points,

            "feedback": (

                answer.feedback

                if answer is not None

                else "This question was not answered."

            ),

            "explanation": question.explanation,

            "concept": question.concept

        })

    score = attempt.score or 0

    from app.ai_engine.quiz_scoring import (

        classify_performance,

        get_performance_message

    )

    performance = classify_performance(
        score
    )

    return {

        "quiz_id": quiz.id,

        "quiz_title": quiz.title,

        "topic_title": quiz.topic.title,

        "attempt_id": attempt.id,

        "attempt_number": attempt.attempt_number,

        "total_questions": attempt.total_questions,

        "correct_count": attempt.correct_answers,

        "incorrect_count": attempt.incorrect_answers,

        "unanswered_count": attempt.unanswered_questions,

        "total_points": attempt.total_points,

        "earned_points": attempt.earned_points,

        "score": score,

        "passing_score": quiz.passing_score,

        "passed": attempt.passed,

        "performance": performance,

        "performance_message": get_performance_message(
            performance
        ),

        "time_spent_seconds": attempt.time_spent_seconds,

        "submitted_at": (

            attempt.submitted_at.isoformat()

            if attempt.submitted_at

            else None

        ),

        "question_results": question_results,

        "affects_reward": False

    }
