from app.models import (
    Quiz,
    Topic,
    Task,
    StudySession
)

from app.ownership.service import owned_query


# ============================================================
# POST-STUDY QUIZ RECOMMENDATION SERVICE
# ============================================================

def get_session_quiz_recommendations(session):

    result = {
        "available": False,
        "message": "",
        "recommendations": []
    }

    # Verify study session ownership.

    session = owned_query(StudySession).filter_by(
        id=session.id
    ).first()

    if session is None:

        result["message"] = (
            "Study session not found."
        )

        return result

    # Require a completed study session.

    if session.status != "completed":

        result["message"] = (
            "Complete your study session first."
        )

        return result

    # Verify academic task ownership.

    task = owned_query(Task).filter_by(
        id=session.task_id
    ).first()

    if task is None:

        result["message"] = (
            "Academic task not found."
        )

        return result

    # Retrieve only owned learning topics.

    topics = owned_query(Topic).filter_by(
        task_id=task.id,
        course_id=task.course_id
    ).order_by(
        Topic.title.asc()
    ).all()

    if not topics:

        result["message"] = (
            "No learning topics are linked to this task."
        )

        return result

    for topic in topics:

        # Reuse an existing unfinished quiz belonging
        # to the current user.

        existing_quiz = owned_query(Quiz).filter(

            Quiz.topic_id == topic.id,

            Quiz.status.in_([
                "available",
                "saved",
                "in_progress"
            ])

        ).order_by(

            Quiz.created_at.desc(),
            Quiz.id.desc()

        ).first()

        recommendation = {

            "topic_id": topic.id,

            "topic_title": topic.title,

            "quiz_id": (
                existing_quiz.id
                if existing_quiz
                else None
            ),

            "quiz_title": (
                existing_quiz.title
                if existing_quiz
                else None
            ),

            "quiz_status": (
                existing_quiz.status
                if existing_quiz
                else None
            ),

            "existing_quiz": existing_quiz is not None,

            "suggested_question_count": 5,

            "optional": True,

            "affects_reward": False

        }

        result["recommendations"].append(
            recommendation
        )

    result["available"] = bool(
        result["recommendations"]
    )

    result["message"] = (
        "Personalized practice quizzes are available."
    )

    return result