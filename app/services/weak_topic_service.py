from app.models import (
    Topic,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    QuizAnswer
)

from app.ownership.service import owned_query

from app.ai_engine.weak_topic_engine import (
    analyze_weak_topics
)


# ============================================================
# ANALYZE LEARNING TOPIC PERFORMANCE
# ============================================================

def get_topic_performance(topic_id):

    # Verify learning topic ownership.

    topic = owned_query(Topic).filter_by(
        id=topic_id
    ).first()

    if topic is None:

        raise ValueError(
            "Learning topic not found."
        )

    # Retrieve graded attempts belonging to the user.

    attempts = owned_query(QuizAttempt).join(

        Quiz,

        QuizAttempt.quiz_id == Quiz.id

    ).filter(

        Quiz.topic_id == topic.id,

        QuizAttempt.status == "completed",

        QuizAttempt.score.isnot(None)

    ).order_by(

        QuizAttempt.submitted_at.desc(),

        QuizAttempt.id.desc()

    ).all()

    # Use the latest graded attempt for each quiz.

    latest_attempts = {}

    for attempt in attempts:

        if attempt.quiz_id not in latest_attempts:

            latest_attempts[attempt.quiz_id] = attempt

    records = []

    for attempt in latest_attempts.values():

        # Retrieve owned quiz questions.

        questions = owned_query(QuizQuestion).filter_by(
            quiz_id=attempt.quiz_id
        ).all()

        # Retrieve owned student answers.

        answers = owned_query(QuizAnswer).filter_by(
            attempt_id=attempt.id
        ).all()

        valid_question_ids = {
            question.id
            for question in questions
        }

        answer_map = {

            answer.question_id: answer

            for answer in answers

            if answer.question_id in valid_question_ids

        }

        for question in questions:

            answer = answer_map.get(
                question.id
            )

            is_answered = bool(

                answer is not None

                and answer.student_answer

                and answer.student_answer.strip()

            )

            # Ignore improperly evaluated answers.

            if is_answered and answer.is_correct is None:

                continue

            records.append({

                "concept": (
                    question.concept
                    or topic.title
                ),

                "question_id": question.id,

                "attempt_id": attempt.id,

                "is_answered": is_answered,

                "is_correct": (
                    bool(answer.is_correct)
                    if answer is not None
                    else False
                )

            })

    # Run the existing AI analysis engine.

    result = analyze_weak_topics(records)

    result["topic_id"] = topic.id

    result["analyzed_attempts"] = len(
        latest_attempts
    )

    result["analyzed_questions"] = len(
        records
    )

    return result