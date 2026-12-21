from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.ownership.service import owned_query

from app.models import (
    Topic,
    Quiz,
    QuizQuestion,
    QuizAttempt,
    QuizAnswer
)

from app.services.quiz_generation_service import (
    generate_topic_quiz
)

from app.ai_engine.quiz_generator import (
    validate_question
)


# ============================================================
# STUDYAI — QUIZ MANAGEMENT SERVICE
# ============================================================

def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


# ============================================================
# 1. GET INDIVIDUAL QUIZ
# ============================================================

def get_quiz(quiz_id):

    quiz = owned_query(Quiz).filter_by(id=quiz_id).first()

    if quiz is None:

        raise ValueError(
            "Quiz not found."
        )

    return quiz


# ============================================================
# 2. GET INDIVIDUAL ATTEMPT
# ============================================================

def get_attempt(attempt_id):

    attempt = owned_query(QuizAttempt).filter_by(id=attempt_id).first()

    if attempt is None:

        raise ValueError(
            "Quiz attempt not found."
        )

    return attempt


# ============================================================
# 3. CREATE QUIZ FROM STUDY MATERIALS
# ============================================================

def create_quiz_for_topic(
    topic_id,
    question_count=5,
    question_types=None,
    seed=None
):

    topic = owned_query(Topic).filter_by(id=topic_id).first()

    if topic is None:

        raise ValueError(
            "Learning topic not found."
        )

    if (
        type(question_count) is not int
        or not 1 <= question_count <= 20
    ):

        raise ValueError(
            "Question count must be between 1 and 20."
        )

    result = generate_topic_quiz(

        topic_id=topic_id,

        question_count=question_count,

        question_types=question_types,

        seed=seed

    )

    if not result.get("success"):

        raise ValueError(

            result.get(
                "message",
                "Unable to generate a quiz."
            )

        )

    generated_questions = result.get(
        "questions",
        []
    )

    if not generated_questions:

        raise ValueError(
            "No suitable questions were generated."
        )

    for question in generated_questions:

        if not validate_question(question):

            raise ValueError(
                "Generated question failed validation."
            )

    average_difficulty = round(

        sum(

            question["difficulty"]

            for question in generated_questions

        ) / len(generated_questions)

    )

    average_difficulty = max(

        1,

        min(5, average_difficulty)

    )

    try:

        quiz = Quiz(

            topic_id=topic.id,

            title=f"{topic.title} - Practice Quiz"[:250],

            description=(
                "Automatically generated from "
                "your study materials."
            ),

            total_questions=len(
                generated_questions
            ),

            difficulty=average_difficulty,

            status="available",

            generation_method="nlp_rule_based",

            source_material_ids=result.get(
                "material_ids",
                []
            ),

            source_word_count=result.get(
                "source_word_count",
                0
            ),

            passing_score=80.0,

            allow_retake=True

        )

        db.session.add(quiz)

        db.session.flush()

        for number, question in enumerate(
            generated_questions,
            start=1
        ):

            quiz_question = QuizQuestion(

                quiz_id=quiz.id,

                question_number=number,

                question_type=question[
                    "question_type"
                ],

                question_text=question[
                    "question_text"
                ],

                options=question.get(
                    "options",
                    []
                ),

                correct_answer=question[
                    "correct_answer"
                ],

                explanation=question[
                    "explanation"
                ],

                concept=question["concept"],

                source_sentence=question.get(
                    "source_sentence"
                ),

                difficulty=question[
                    "difficulty"
                ],

                points=1.0

            )

            db.session.add(
                quiz_question
            )

        db.session.commit()

        return quiz

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# 4. GET ALL QUIZZES
# ============================================================

def get_all_quizzes(
    include_archived=False
):

    query = owned_query(Quiz)

    if not include_archived:

        query = query.filter(
            Quiz.status != "archived"
        )

    return query.order_by(

        Quiz.created_at.desc(),

        Quiz.id.desc()

    ).all()


# ============================================================
# 5. GET TOPIC-SPECIFIC QUIZZES
# ============================================================

def get_topic_quizzes(
    topic_id,
    include_archived=False
):

    topic = owned_query(Topic).filter_by(id=topic_id).first()

    if topic is None:

        raise ValueError(
            "Learning topic not found."
        )

    query = owned_query(Quiz).filter_by(
        topic_id=topic_id
    )

    if not include_archived:

        query = query.filter(
            Quiz.status != "archived"
        )

    return query.order_by(

        Quiz.created_at.desc(),

        Quiz.id.desc()

    ).all()


# ============================================================
# 6. SAVE QUIZ FOR LATER
# ============================================================

def save_quiz_for_later(quiz_id):

    quiz = get_quiz(quiz_id)

    if quiz.status == "saved":

        return quiz

    if quiz.status not in (
        "available",
        "skipped"
    ):

        raise ValueError(
            "This quiz cannot be saved for later."
        )

    try:

        quiz.status = "saved"

        quiz.saved_at = utc_now()

        quiz.skipped_at = None

        db.session.commit()

        return quiz

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# 7. SKIP OPTIONAL QUIZ
# ============================================================

def skip_quiz(quiz_id):

    quiz = get_quiz(quiz_id)

    if quiz.status == "skipped":

        return quiz

    if quiz.status not in (
        "available",
        "saved"
    ):

        raise ValueError(
            "This quiz cannot be skipped."
        )

    try:

        quiz.status = "skipped"

        quiz.skipped_at = utc_now()

        quiz.saved_at = None

        # IMPORTANT:
        # Do not modify topic completion.
        # Do not modify quiz scores.
        # Do not modify study rewards.
        # Do not create a failed attempt.

        db.session.commit()

        return quiz

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# 8. GET ACTIVE QUIZ ATTEMPT
# ============================================================

def get_active_attempt(quiz_id):

    return owned_query(QuizAttempt).filter_by(

        quiz_id=quiz_id,

        status="in_progress"

    ).order_by(

        QuizAttempt.attempt_number.desc()

    ).first()


# ============================================================
# 9. START QUIZ ATTEMPT
# ============================================================

def start_quiz_attempt(quiz_id):

    quiz = get_quiz(quiz_id)

    if quiz.status == "archived":

        raise ValueError(
            "Archived quizzes cannot be started."
        )

    existing_attempt = get_active_attempt(
        quiz_id
    )

    # Prevent duplicate attempts when refreshing

    if existing_attempt is not None:

        return existing_attempt

    if quiz.status == "in_progress":

        raise ValueError(
            "Quiz status is inconsistent. "
            "No active attempt was found."
        )

    if (
        quiz.attempt_count > 0
        and not quiz.allow_retake
    ):

        raise ValueError(
            "Retaking this quiz is disabled."
        )

    if not quiz.questions:

        raise ValueError(
            "This quiz contains no questions."
        )

    if len(quiz.questions) != quiz.total_questions:

        raise ValueError(
            "Quiz question count is inconsistent."
        )

    previous_attempt = owned_query(QuizAttempt).filter_by(

        quiz_id=quiz_id

    ).order_by(

        QuizAttempt.attempt_number.desc()

    ).first()

    next_attempt_number = (

        previous_attempt.attempt_number + 1

        if previous_attempt

        else 1

    )

    total_points = sum(

        question.points

        for question in quiz.questions

    )

    try:

        # Atomically claim the quiz for a new attempt.

        updated = owned_query(Quiz).filter(

            Quiz.id == quiz.id,

            Quiz.status.in_([

                "available",

                "saved",

                "skipped",

                "completed"

            ])

        ).update(

            {

                Quiz.status: "in_progress",

                Quiz.saved_at: None,

                Quiz.skipped_at: None,

                Quiz.updated_at: utc_now()

            },

            synchronize_session=False

        )

        if updated != 1:

            db.session.rollback()

            existing_attempt = get_active_attempt(
                quiz_id
            )

            if existing_attempt:

                return existing_attempt

            raise ValueError(
                "Unable to start this quiz right now."
            )

        attempt = QuizAttempt(

            quiz_id=quiz.id,

            attempt_number=next_attempt_number,

            status="in_progress",

            total_questions=len(
                quiz.questions
            ),

            total_points=total_points,

            earned_points=0.0,

            correct_answers=0,

            incorrect_answers=0,

            unanswered_questions=len(
                quiz.questions
            ),

            score=None,

            passed=None,

            started_at=utc_now()

        )

        db.session.add(attempt)

        db.session.commit()

        return attempt

    except IntegrityError:

        db.session.rollback()

        existing_attempt = get_active_attempt(
            quiz_id
        )

        if existing_attempt:

            return existing_attempt

        raise ValueError(
            "Unable to create the quiz attempt."
        )

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# 10. RESUME UNFINISHED QUIZ
# ============================================================

def resume_quiz_attempt(quiz_id):

    quiz = get_quiz(quiz_id)

    if quiz.status != "in_progress":

        raise ValueError(
            "This quiz is not currently in progress."
        )

    attempt = get_active_attempt(
        quiz_id
    )

    if attempt is None:

        raise ValueError(
            "No unfinished quiz attempt was found."
        )

    return attempt


# ============================================================
# 11. SAVE INDIVIDUAL STUDENT ANSWER
# ============================================================

def save_student_answer(
    attempt_id,
    question_id,
    student_answer
):

    attempt = get_attempt(
        attempt_id
    )

    if attempt.status != "in_progress":

        raise ValueError(
            "Completed or abandoned attempts "
            "cannot be modified."
        )

    if attempt.quiz.status != "in_progress":

        raise ValueError(
            "This quiz is not active."
        )

    question = owned_query(QuizQuestion).filter_by(id=question_id).first()

    if question is None:

        raise ValueError(
            "Question not found."
        )

    # Prevent answers from another quiz

    if question.quiz_id != attempt.quiz_id:

        raise ValueError(
            "This question does not belong "
            "to the current quiz."
        )

    if student_answer is None:

        student_answer = ""

    if not isinstance(
        student_answer,
        str
    ):

        raise ValueError(
            "Answer must be text."
        )

    student_answer = student_answer.strip()

    if len(student_answer) > 1000:

        raise ValueError(
            "Answer cannot exceed 1000 characters."
        )

    # Validate multiple-choice and true/false answers

    if question.question_type in (

        "multiple_choice",

        "true_false"

    ):

        if (

            student_answer

            and student_answer not in question.options

        ):

            raise ValueError(
                "Invalid answer option."
            )

    try:

        answer = owned_query(QuizAnswer).filter_by(

            attempt_id=attempt.id,

            question_id=question.id

        ).first()

        if answer is None:

            answer = QuizAnswer(

                attempt_id=attempt.id,

                question_id=question.id

            )

            db.session.add(answer)

        answer.student_answer = (

            student_answer

            if student_answer

            else None

        )

        answer.answered_at = (

            utc_now()

            if student_answer

            else None

        )

        # Evaluation happens only after submission.

        answer.normalized_answer = None

        answer.is_correct = None

        answer.points_awarded = 0.0

        answer.feedback = None

        answer.evaluation_method = None

        answer.evaluated_at = None

        db.session.flush()

        answered_count = owned_query(QuizAnswer).filter(

            QuizAnswer.attempt_id == attempt.id,

            QuizAnswer.question_id.in_(
                owned_query(QuizQuestion).filter_by(
                    quiz_id=attempt.quiz_id
                ).with_entities(QuizQuestion.id)
            ),

            QuizAnswer.student_answer.isnot(None),

            QuizAnswer.student_answer != ""

        ).count()

        attempt.unanswered_questions = max(

            0,

            attempt.total_questions - answered_count

        )

        db.session.commit()

        return answer

    except IntegrityError as exc:

        db.session.rollback()

        raise ValueError(
            "Answer could not be saved. Please retry."
        ) from exc

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# 12. RETRIEVE STUDENT-SAFE QUIZ DATA
# ============================================================

def get_attempt_data(attempt_id):

    attempt = get_attempt(
        attempt_id
    )

    if attempt.status != "in_progress":

        raise ValueError(
            "This quiz attempt is no longer active."
        )

    quiz = attempt.quiz

    valid_question_ids = {question.id for question in quiz.questions}

    saved_answers = {

        answer.question_id: answer.student_answer

        for answer in owned_query(QuizAnswer).filter_by(
            attempt_id=attempt.id
        ).all()

        if answer.student_answer
        and answer.question_id in valid_question_ids

    }

    questions = []

    for question in quiz.questions:

        public_question = question.to_public_dict()

        public_question["student_answer"] = (
            saved_answers.get(
                question.id,
                ""
            )
        )

        questions.append(
            public_question
        )

    return {

        "quiz_id": quiz.id,

        "quiz_title": quiz.title,

        "topic_id": quiz.topic_id,

        "topic_title": quiz.topic.title,

        "attempt_id": attempt.id,

        "attempt_number": attempt.attempt_number,

        "total_questions": attempt.total_questions,

        "answered_questions": len(
            saved_answers
        ),

        "unanswered_questions": max(

            0,

            attempt.total_questions
            - len(saved_answers)

        ),

        "progress_percentage": (
            attempt.progress_percentage
        ),

        "passing_score": quiz.passing_score,

        "questions": questions,

        "started_at": (
            attempt.started_at.isoformat() + "Z"
        ),

        "is_required": False,

        "affects_reward": False

    }


# ============================================================
# 13. ABANDON AN UNFINISHED ATTEMPT
# ============================================================

def abandon_quiz_attempt(attempt_id):

    attempt = get_attempt(
        attempt_id
    )

    if attempt.status == "abandoned":

        return attempt

    if attempt.status != "in_progress":

        raise ValueError(
            "Only active attempts can be abandoned."
        )

    quiz = attempt.quiz

    try:

        now = utc_now()

        elapsed_seconds = max(

            0,

            int(

                (
                    now - attempt.started_at
                ).total_seconds()

            )

        )

        attempt.status = "abandoned"

        attempt.score = None

        attempt.passed = None

        attempt.time_spent_seconds = (
            elapsed_seconds
        )

        if quiz.attempt_count > 0:

            quiz.status = "completed"

        else:

            quiz.status = "saved"

            quiz.saved_at = now

        db.session.commit()

        return attempt

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# 14. RETAKE A COMPLETED QUIZ
# ============================================================

def retake_quiz(quiz_id):

    quiz = get_quiz(
        quiz_id
    )

    if not quiz.allow_retake:

        raise ValueError(
            "Quiz retakes are disabled."
        )

    if quiz.status == "archived":

        raise ValueError(
            "Archived quizzes cannot be retaken."
        )

    if quiz.attempt_count == 0:

        raise ValueError(
            "Complete the quiz before retaking it."
        )

    existing_attempt = get_active_attempt(
        quiz_id
    )

    if existing_attempt:

        return existing_attempt

    return start_quiz_attempt(
        quiz_id
    )


# ============================================================
# 15. GET QUIZ ATTEMPT HISTORY
# ============================================================

def get_quiz_history(
    quiz_id,
    include_abandoned=False
):

    quiz = get_quiz(
        quiz_id
    )

    query = owned_query(QuizAttempt).filter_by(

        quiz_id=quiz.id

    )

    if not include_abandoned:

        query = query.filter(

            QuizAttempt.status == "completed"

        )

    return query.order_by(

        QuizAttempt.attempt_number.desc()

    ).all()


# ============================================================
# 16. GET QUIZ PERFORMANCE STATISTICS
# ============================================================

def get_quiz_statistics(topic_id=None):

    query = owned_query(Quiz).filter(

        Quiz.status != "archived"

    )

    if topic_id is not None:

        topic = owned_query(Topic).filter_by(id=topic_id).first()

        if topic is None:

            raise ValueError(
                "Learning topic not found."
            )

        query = query.filter(

            Quiz.topic_id == topic_id

        )

    quizzes = query.all()

    total_quizzes = len(
        quizzes
    )

    available_quizzes = 0

    saved_quizzes = 0

    completed_quizzes = 0

    skipped_quizzes = 0

    active_quizzes = 0

    assessed_quizzes = 0

    passed_attempts = 0

    total_study_seconds = 0

    scores = []

    latest_scores = []

    for quiz in quizzes:

        if quiz.status == "available":

            available_quizzes += 1

        elif quiz.status == "saved":

            saved_quizzes += 1

        elif quiz.status == "completed":

            completed_quizzes += 1

        elif quiz.status == "skipped":

            skipped_quizzes += 1

        elif quiz.status == "in_progress":

            active_quizzes += 1

        if quiz.is_assessed:

            assessed_quizzes += 1

        if quiz.latest_score is not None:

            latest_scores.append(
                quiz.latest_score
            )

        for attempt in quiz.completed_attempts:

            scores.append(
                attempt.score
            )

            total_study_seconds += (
                attempt.time_spent_seconds or 0
            )

            if attempt.passed:

                passed_attempts += 1

    total_attempts = len(
        scores
    )

    average_score = (

        round(

            sum(scores) / total_attempts,

            2

        )

        if total_attempts

        else None

    )

    latest_average_score = (

        round(

            sum(latest_scores)
            / len(latest_scores),

            2

        )

        if latest_scores

        else None

    )

    pass_rate = (

        round(

            passed_attempts
            / total_attempts * 100,

            2

        )

        if total_attempts

        else None

    )

    return {

        "total_quizzes": total_quizzes,

        "available_quizzes": available_quizzes,

        "saved_quizzes": saved_quizzes,

        "completed_quizzes": completed_quizzes,

        "skipped_quizzes": skipped_quizzes,

        "active_quizzes": active_quizzes,

        "assessed_quizzes": assessed_quizzes,

        "unassessed_quizzes": (
            total_quizzes - assessed_quizzes
        ),

        "total_attempts": total_attempts,

        "passed_attempts": passed_attempts,

        "average_score": average_score,

        "latest_average_score": (
            latest_average_score
        ),

        "highest_score": (

            max(scores)

            if scores

            else None

        ),

        "lowest_score": (

            min(scores)

            if scores

            else None

        ),

        "pass_rate": pass_rate,

        "total_quiz_seconds": (
            total_study_seconds
        ),

        "total_quiz_minutes": round(

            total_study_seconds / 60,

            2

        )

    }


# ============================================================
# 17. ARCHIVE QUIZ WITHOUT DELETING HISTORY
# ============================================================

def archive_quiz(quiz_id):

    quiz = get_quiz(
        quiz_id
    )

    if quiz.status == "archived":

        return quiz

    if get_active_attempt(quiz_id):

        raise ValueError(
            "Finish or abandon the active quiz "
            "before archiving it."
        )

    try:

        quiz.status = "archived"

        db.session.commit()

        return quiz

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# 18. RESTORE ARCHIVED QUIZ
# ============================================================

def restore_quiz(quiz_id):

    quiz = get_quiz(
        quiz_id
    )

    if quiz.status != "archived":

        raise ValueError(
            "This quiz is not archived."
        )

    try:

        if quiz.attempt_count > 0:

            quiz.status = "completed"

        elif quiz.skipped_at is not None:

            quiz.status = "skipped"

        elif quiz.saved_at is not None:

            quiz.status = "saved"

        else:

            quiz.status = "available"

        db.session.commit()

        return quiz

    except Exception:

        db.session.rollback()

        raise