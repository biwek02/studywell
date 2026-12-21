from decimal import Decimal, ROUND_HALF_UP

import math

from app.ai_engine.quiz_evaluator import (
    evaluate_answer
)


# ============================================================
# VALIDATE PASSING SCORE
# ============================================================

def validate_passing_score(passing_score):

    if isinstance(passing_score, bool):

        raise ValueError(
            "Invalid passing score."
        )

    try:

        passing_score = float(passing_score)

    except (TypeError, ValueError):

        raise ValueError(
            "Passing score must be numeric."
        )

    if (
        not math.isfinite(passing_score)
        or not 0 <= passing_score <= 100
    ):

        raise ValueError(
            "Passing score must be between 0 and 100."
        )

    return passing_score


# ============================================================
# CLASSIFY PERFORMANCE
# ============================================================

def classify_performance(score):

    if score >= 90:

        return "excellent"

    elif score >= 80:

        return "very_good"

    elif score >= 70:

        return "good"

    elif score >= 60:

        return "needs_improvement"

    else:

        return "needs_revision"


# ============================================================
# PERFORMANCE MESSAGE
# ============================================================

def get_performance_message(performance):

    messages = {

        "excellent": (

            "Excellent work! You demonstrated a strong "
            "understanding of this topic."

        ),

        "very_good": (

            "Very good work! Review the remaining "
            "incorrect answers."

        ),

        "good": (

            "Good progress! Continue practicing "
            "to strengthen your understanding."

        ),

        "needs_improvement": (

            "Keep practicing. Review the concepts "
            "that caused difficulty."

        ),

        "needs_revision": (

            "Additional revision is recommended "
            "before attempting another quiz."

        )

    }

    return messages.get(

        performance,

        "Keep practicing."

    )


# ============================================================
# EVALUATE COMPLETE QUIZ
# ============================================================

def evaluate_quiz(
    questions,
    passing_score=70
):

    passing_score = validate_passing_score(
        passing_score
    )

    if not isinstance(
        questions,
        (list, tuple)
    ):

        raise ValueError(
            "Questions must be provided as a list."
        )

    if not questions:

        raise ValueError(
            "Cannot evaluate an empty quiz."
        )

    total_questions = len(questions)

    correct_count = 0

    incorrect_count = 0

    unanswered_count = 0

    total_points = Decimal("0")

    earned_points = Decimal("0")

    question_results = []

    processed_ids = set()


    # ========================================================
    # EVALUATE INDIVIDUAL QUESTIONS
    # ========================================================

    for index, question in enumerate(

        questions,

        start=1

    ):

        if not isinstance(question, dict):

            raise ValueError(
                "Invalid question format."
            )

        question_id = question.get(

            "id",

            index

        )

        if question_id in processed_ids:

            raise ValueError(
                "Duplicate question ID detected."
            )

        processed_ids.add(
            question_id
        )


        # Evaluate the student's answer.

        evaluation = evaluate_answer(

            question_type=question.get(
                "question_type"
            ),

            correct_answer=question.get(
                "correct_answer"
            ),

            student_answer=question.get(
                "student_answer"
            ),

            points=question.get(
                "points",
                1
            ),

            accepted_answers=question.get(
                "accepted_answers"
            ),

            explanation=question.get(
                "explanation"
            ),

            case_sensitive=question.get(
                "case_sensitive",
                True
            )

        )


        # Calculate available and earned points.

        total_points += Decimal(

            str(evaluation["max_points"])

        )

        earned_points += Decimal(

            str(evaluation["earned_points"])

        )


        # Calculate answer statistics.

        if not evaluation["is_answered"]:

            unanswered_count += 1

        elif evaluation["is_correct"]:

            correct_count += 1

        else:

            incorrect_count += 1


        # ====================================================
        # COMPLETE QUESTION RESULT DATA
        # ====================================================

        evaluation["question_id"] = question_id


        # Preserve the question type required by
        # quiz_submission_service.py.

        evaluation.setdefault(

            "question_type",

            question.get("question_type")

        )


        evaluation["question_number"] = question.get(

            "question_number",

            index

        )

        evaluation["question_text"] = question.get(

            "question_text",

            ""

        )

        evaluation["concept"] = question.get(

            "concept",

            ""

        )

        question_results.append(
            evaluation
        )


    # ========================================================
    # VALIDATE TOTAL POINTS
    # ========================================================

    if not total_points.is_finite() or total_points <= 0:

        raise ValueError(

            "Quiz must contain a positive, finite "
            "number of available points."

        )

    if (

        not earned_points.is_finite()

        or earned_points < 0

        or earned_points > total_points

    ):

        raise ValueError(

            "Invalid earned points calculated."

        )


    # ========================================================
    # CALCULATE PERCENTAGE SCORE
    # ========================================================

    raw_score = (

        earned_points / total_points

    ) * Decimal("100")

    rounded_score = raw_score.quantize(

        Decimal("0.01"),

        rounding=ROUND_HALF_UP

    )

    score = float(
        rounded_score
    )


    # ========================================================
    # CALCULATE PASSING STATUS
    # ========================================================

    passed = rounded_score >= Decimal(

        str(passing_score)

    )


    # ========================================================
    # CLASSIFY ACADEMIC PERFORMANCE
    # ========================================================

    performance = classify_performance(
        score
    )

    answered_count = (

        correct_count +

        incorrect_count

    )

    completion_percentage = round(

        answered_count / total_questions * 100,

        2

    )


    # ========================================================
    # RETURN COMPLETE QUIZ RESULTS
    # ========================================================

    return {

        "total_questions": total_questions,

        "answered_count": answered_count,

        "correct_count": correct_count,

        "incorrect_count": incorrect_count,

        "unanswered_count": unanswered_count,

        "total_points": float(total_points),

        "earned_points": float(earned_points),

        "score": score,

        "passing_score": passing_score,

        "passed": passed,

        "performance": performance,

        "performance_message": get_performance_message(

            performance

        ),

        "completion_percentage": completion_percentage,

        "question_results": question_results

    }