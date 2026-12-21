from hashlib import sha256

from app.extensions import db

from app.models import (
    Task,
    Quiz,
    Topic
)

from app.ownership.service import owned_query

from app.services.revision_service import (
    get_revision_recommendations
)

from app.services.task_service import (
    validate_task,
    calculate_initial_priority
)

from app.services.priority_service import (
    calculate_task_priority
)


# ============================================================
# CREATE ADAPTIVE REVISION TASKS
# ============================================================

def create_revision_tasks(topic_id):

    # Verify learning topic ownership.

    topic = owned_query(Topic).filter_by(
        id=topic_id
    ).first()

    if topic is None:

        raise ValueError(
            "Learning topic not found."
        )

    # Verify quiz ownership.

    quiz = owned_query(Quiz).filter_by(
        topic_id=topic.id
    ).first()

    if quiz is None:

        raise ValueError(
            "No quizzes found for this learning topic."
        )

    course_id = topic.course_id

    topic_title = topic.title

    # Preserve the topic reference without moving
    # the original task-topic relationship.

    topic_reference = (
        f"[StudyAI revision topic: {topic.id}]"
    )

    # Generate the personalized revision plan.

    plan = get_revision_recommendations(

        topic.id,

        max_daily_minutes=90,

        planning_days=7

    )

    recommendations = plan["recommendations"]

    created = 0

    skipped = 0

    total_minutes = 0

    try:

        for recommendation in recommendations:

            concept = recommendation["concept"]

            title = recommendation["title"]

            # Keep long task titles unique and valid.

            if len(title) > 200:

                suffix = sha256(

                    title.encode("utf-8")

                ).hexdigest()[:12]

                title = title[:187] + "-" + suffix

            # Prevent duplicate unfinished revision tasks.

            existing = owned_query(Task).filter_by(

                course_id=course_id,

                title=title,

                task_type="revision",

                completed=False,

                source="adaptive_revision"

            ).filter(

                db.or_(

                    Task.description.startswith(
                        topic_reference
                    ),

                    Task.topics.any(
                        id=topic.id
                    )

                )

            ).first()

            if existing:

                skipped += 1

                continue

            # Validate through the existing task service.

            data = validate_task({

                "title": title,

                "task_type": "revision",

                "estimated_minutes": recommendation[
                    "estimated_minutes"
                ],

                "due_date": recommendation[
                    "target_date"
                ],

                "description": (

                    f"{topic_reference}\n\n"

                    f"Learning topic: {topic_title}\n"

                    f"Personalized revision for {concept}. "

                    f"{recommendation['reason']} "

                    "The deadline is a suggested revision target."

                )

            })

            # Create a revision task under the owned course.

            task = Task(

                course_id=course_id,

                title=data["title"],

                task_type=data["task_type"],

                description=data["description"],

                due_date=data["due_date"],

                estimated_minutes=data["estimated_minutes"],

                completed_minutes=0,

                priority=calculate_initial_priority(
                    "revision"
                ),

                confirmed=True,

                completed=False,

                source="adaptive_revision"

            )

            # Do not use task.topics.append(topic).
            # That would move the original topic relationship.

            db.session.add(task)

            db.session.flush()

            # Calculate academic task priority.

            priority_result = calculate_task_priority(
                task
            )

            task.priority = priority_result["score"]

            created += 1

            total_minutes += task.estimated_minutes

        db.session.commit()

    except Exception:

        db.session.rollback()

        raise

    return {

        "created": created,

        "skipped": skipped,

        "total_minutes": total_minutes,

        "topic_id": topic_id,

        "topic_title": topic_title

    }