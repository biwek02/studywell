from datetime import datetime, timezone

from app.extensions import db

from app.models import (
    Course,
    Task,
    Topic
)

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)


# ============================================================
# CREATE PERSONAL LEARNING TOPIC
# ============================================================

def create_topic(
    course_id,
    title,
    estimated_minutes=30,
    difficulty=3,
    description=None,
    task_id=None,
    source="manual"
):

    course = get_owned_or_404(
        Course,
        course_id
    )

    course_id = course.id

    title = (title or "").strip()

    if not title:

        raise ValueError(
            "Topic title is required."
        )

    if len(title) > 200:

        raise ValueError(
            "Topic title is too long."
        )

    estimated_minutes = int(estimated_minutes)

    difficulty = int(difficulty)

    if not 1 <= estimated_minutes <= 3000:

        raise ValueError(
            "Study duration must be between 1 and 3000 minutes."
        )

    if not 1 <= difficulty <= 5:

        raise ValueError(
            "Difficulty must be between 1 and 5."
        )

    # Validate linked task ownership.

    if task_id is not None:

        task = get_owned_or_404(

            Task,

            task_id

        )

        if task.course_id != course_id:

            raise ValueError(
                "Invalid task for this course."
            )

    # Check duplicate topics within the user's course.

    existing = owned_query(Topic).filter(

        Topic.course_id == course_id,

        db.func.lower(Topic.title) == title.lower()

    ).first()

    if existing:

        raise ValueError(
            "This topic already exists."
        )

    topic = Topic(

        course_id=course_id,

        task_id=task_id,

        title=title,

        description=description,

        estimated_minutes=estimated_minutes,

        difficulty=difficulty,

        completed_minutes=0,

        completed=False,

        quiz_score=None,

        quiz_attempts=0,

        revision_recommended=False,

        source=source

    )

    try:

        db.session.add(topic)

        db.session.commit()

        return topic

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# GET TOPICS FROM OWNED COURSE
# ============================================================

def get_course_topics(course_id):

    course = get_owned_or_404(

        Course,

        course_id

    )

    return owned_query(Topic).filter_by(

        course_id=course.id

    ).order_by(

        Topic.completed.asc(),

        Topic.created_at.asc()

    ).all()


# ============================================================
# GET ALL PERSONAL LEARNING TOPICS
# ============================================================

def get_all_topics():

    return owned_query(Topic).order_by(

        Topic.completed.asc(),

        Topic.created_at.desc()

    ).all()


# ============================================================
# UPDATE PERSONAL LEARNING PROGRESS
# ============================================================

def update_topic_progress(
    topic_id,
    studied_minutes
):

    topic = get_owned_or_404(

        Topic,

        topic_id

    )

    studied_minutes = int(studied_minutes)

    if studied_minutes < 0:

        raise ValueError(
            "Study duration cannot be negative."
        )

    if topic.completed:

        return topic

    try:

        topic.completed_minutes = (

            (topic.completed_minutes or 0)

            + studied_minutes

        )

        if (

            topic.completed_minutes

            >= topic.estimated_minutes

        ):

            topic.completed = True

            topic.completed_at = datetime.now(
                timezone.utc
            )

        db.session.commit()

        return topic

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# PERSONAL LEARNING TOPIC STATISTICS
# ============================================================

def get_topic_statistics(course_id=None):

    query = owned_query(Topic)

    if course_id is not None:

        course = get_owned_or_404(

            Course,

            course_id

        )

        query = query.filter_by(

            course_id=course.id

        )

    topics = query.all()

    total = len(topics)

    completed = sum(

        1 for topic in topics

        if topic.completed

    )

    in_progress = sum(

        1 for topic in topics

        if not topic.completed

        and topic.completed_minutes > 0

    )

    not_started = sum(

        1 for topic in topics

        if not topic.completed

        and topic.completed_minutes == 0

    )

    assessed = [

        topic.quiz_score

        for topic in topics

        if topic.quiz_score is not None

    ]

    average_score = (

        round(
            sum(assessed) / len(assessed),
            1
        )

        if assessed else None

    )

    completion_rate = (

        round(
            (completed / total) * 100,
            1
        )

        if total else 0

    )

    return {

        "total_topics": total,

        "completed_topics": completed,

        "in_progress_topics": in_progress,

        "not_started_topics": not_started,

        "completion_rate": completion_rate,

        "assessed_topics": len(assessed),

        "unassessed_topics": total - len(assessed),

        "average_quiz_score": average_score

    }


# ============================================================
# DELETE OWNED LEARNING TOPIC
# ============================================================

def delete_topic(topic_id):

    topic = get_owned_or_404(

        Topic,

        topic_id

    )

    try:

        db.session.delete(topic)

        db.session.commit()

    except Exception:

        db.session.rollback()

        raise