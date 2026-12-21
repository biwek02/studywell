import math
import unicodedata


SUPPORTED_QUESTION_TYPES = {

    "multiple_choice",

    "true_false",

    "fill_blank"

}


def normalize_answer(answer, case_sensitive=True):

    if answer is None:

        return ""

    if not isinstance(answer, str):

        raise ValueError(
            "Answers must be text."
        )

    answer = unicodedata.normalize(
        "NFC",
        answer
    )

    answer = " ".join(
        answer.strip().split()
    )

    if not case_sensitive:

        answer = answer.casefold()

    return answer


def validate_points(points):

    if isinstance(points, bool):

        raise ValueError(
            "Invalid question points."
        )

    try:

        points = float(points)

    except (TypeError, ValueError):

        raise ValueError(
            "Question points must be numeric."
        )

    if not math.isfinite(points) or points <= 0:

        raise ValueError(
            "Question points must be greater than zero."
        )

    return points


def evaluate_answer(

    question_type,

    correct_answer,

    student_answer,

    points=1,

    accepted_answers=None,

    explanation=None,

    case_sensitive=True

):

    if question_type not in SUPPORTED_QUESTION_TYPES:

        raise ValueError(
            "Unsupported question type."
        )

    points = validate_points(points)

    correct = normalize_answer(
        correct_answer
    )

    if not correct:

        raise ValueError(
            "Correct answer cannot be empty."
        )

    student = normalize_answer(
        student_answer
    )

    if accepted_answers is not None:

        if not isinstance(accepted_answers, (list, tuple)):

            raise ValueError(
                "Alternative answers must be a list."
            )

        for alternative in accepted_answers:

            if not normalize_answer(alternative):

                raise ValueError(
                    "Alternative answers cannot be empty."
                )

    # Validate true-or-false answer keys.

    if question_type == "true_false":

        if correct.casefold() not in ("true", "false"):

            raise ValueError(
                "Invalid true-or-false answer key."
            )

    # Prepare evaluation results.

    result = {

        "question_type": question_type,

        "student_answer": student_answer,

        "correct_answer": correct_answer,

        "is_correct": False,

        "is_answered": bool(student),

        "earned_points": 0.0,

        "max_points": points,

        "feedback": "",

        "explanation": explanation or None

    }

    # Handle unanswered questions.

    if not student:

        result["feedback"] = (
            "This question was not answered."
        )

        return result

    # Multiple-choice evaluation.

    if question_type == "multiple_choice":

        is_correct = student == correct

    # True-or-false evaluation.

    elif question_type == "true_false":

        is_correct = (

            student.casefold() == correct.casefold()

        )

    # Fill-in-the-blank evaluation.

    elif question_type == "fill_blank":

        valid_answers = [

            correct_answer

        ]

        if accepted_answers:

            valid_answers.extend(
                accepted_answers
            )

        normalized_answers = {

            normalize_answer(

                answer,

                case_sensitive=case_sensitive

            )

            for answer in valid_answers

        }

        normalized_student = normalize_answer(

            student_answer,

            case_sensitive=case_sensitive

        )

        is_correct = (

            normalized_student in normalized_answers

        )

    else:

        is_correct = False

    # Assign points and feedback.

    result["is_correct"] = is_correct

    if is_correct:

        result["earned_points"] = points

        result["feedback"] = (
            "Correct answer. Great work!"
        )

    else:

        result["feedback"] = (
            "Incorrect answer. Review the correct answer."
        )

    return result