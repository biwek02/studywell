from datetime import datetime, timezone

from app.extensions import db

from app.models import (
    Topic,
    Task,
    StudySession
)

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)


# ============================================================
# SYNCHRONIZE PERSONAL TASK AND LEARNING TOPIC
# ============================================================

def synchronize_task_topic(task_id):

    task = get_owned_or_404(

        Task,

        task_id

    )

    # Retrieve only learning topics owned by the current user.

    topics = owned_query(Topic).filter_by(

        task_id=task.id

    ).all()

    if not topics:

        return {

            "success": False,

            "message": "No linked topic found."

        }

    if len(topics) > 1:

        return {

            "success": False,

            "message": "Multiple topics require time allocation."

        }

    topic = topics[0]

    # Verify the topic and task belong to the same course.

    if topic.course_id != task.course_id:

        raise ValueError(
            "Course mismatch."
        )

    # Retrieve only this student's completed study sessions.

    completed_sessions = owned_query(
        StudySession
    ).filter_by(

        task_id=task.id,

        status="completed"

    ).all()

    # Calculate total verified study minutes.

    total_minutes = sum(

        max(
            0,
            session.actual_minutes or 0
        )

        for session in completed_sessions

    )

    previous_minutes = (

        topic.completed_minutes or 0

    )

    # Preserve previously recorded progress.

    topic.completed_minutes = max(

        previous_minutes,

        total_minutes

    )

    newly_completed = False

    # Automatically complete the topic.

    if (

        topic.completed_minutes >= topic.estimated_minutes

        and not topic.completed

    ):

        topic.completed = True

        topic.completed_at = datetime.now(
            timezone.utc
        )

        newly_completed = True

    return {

        "success": True,

        "topic_id": topic.id,

        "topic_title": topic.title,

        "completed_minutes": topic.completed_minutes,

        "remaining_minutes": topic.remaining_minutes,

        "progress": topic.progress_percentage,

        "completed": topic.completed,

        "newly_completed": newly_completed

    }


# ============================================================
# SYNCHRONIZE ALL PERSONAL LEARNING TOPICS
# ============================================================

def synchronize_all_topics():

    linked_topics = owned_query(
        Topic
    ).filter(

        Topic.task_id.isnot(None)

    ).all()

    task_ids = {

        topic.task_id

        for topic in linked_topics

    }

    results = []

    try:

        for task_id in task_ids:

            result = synchronize_task_topic(

                task_id

            )

            results.append(result)

        db.session.commit()

        return results

    except Exception:

        db.session.rollback()

        raise