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
# PERSONAL AUTOMATIC TOPIC IMPORT SERVICE
# ============================================================

def import_confirmed_tasks(course_id=None):

    # Retrieve only the current user's confirmed tasks.

    query = owned_query(Task).filter_by(

        confirmed=True

    )

    # Validate selected course ownership.

    if course_id is not None:

        course = get_owned_or_404(

            Course,

            course_id

        )

        query = query.filter_by(

            course_id=course.id

        )

    tasks = query.all()

    created = 0

    skipped = 0

    conflicts = 0

    try:

        for task in tasks:

            # Prevent duplicate linked topics.

            existing_link = owned_query(Topic).filter_by(

                task_id=task.id

            ).first()

            if existing_link:

                skipped += 1

                continue

            # Validate task title.

            title = (task.title or "").strip()

            if not title:

                skipped += 1

                continue

            title = title[:200]

            # Check existing personal topic titles.

            existing_title = owned_query(Topic).filter(

                Topic.course_id == task.course_id,

                db.func.lower(Topic.title) == title.lower()

            ).first()

            if existing_title:

                conflicts += 1

                continue

            # Calculate estimated study duration.

            estimated_minutes = max(

                1,

                task.estimated_minutes or 30

            )

            # Preserve existing academic progress.

            completed_minutes = max(

                0,

                task.completed_minutes or 0

            )

            # Determine completion status.

            completed = (

                completed_minutes >= estimated_minutes

            )

            # Use course difficulty when available.

            difficulty = 3

            if task.course is not None:

                difficulty = min(

                    5,

                    max(

                        1,

                        task.course.difficulty or 3

                    )

                )

            # Create topic under the user's existing course.

            topic = Topic(

                course_id=task.course_id,

                task_id=task.id,

                title=title,

                description=task.description,

                estimated_minutes=estimated_minutes,

                completed_minutes=completed_minutes,

                difficulty=difficulty,

                completed=completed,

                completed_at=(

                    datetime.now(timezone.utc)

                    if completed

                    else None

                ),

                source="task_import",

                quiz_score=None,

                quiz_attempts=0,

                revision_recommended=False

            )

            db.session.add(topic)

            created += 1

        if created > 0:

            db.session.commit()

        return {

            "success": True,

            "total_tasks": len(tasks),

            "created": created,

            "skipped": skipped,

            "conflicts": conflicts

        }

    except Exception:

        db.session.rollback()

        raise