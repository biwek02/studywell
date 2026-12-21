from datetime import datetime, timezone, timedelta

from app.models import (
    Course,
    Task,
    StudySession,
    FocusSession,
    QuizAttempt
)

from app.ownership.service import owned_query

from app.services.weak_topic_service import (
    get_topic_performance
)


# ============================================================
# PERSONAL ACADEMIC PERFORMANCE ANALYTICS
# ============================================================

def get_academic_analytics():

    # Retrieve courses belonging to the current user.

    courses = owned_query(Course).order_by(
        Course.name
    ).all()

    # Retrieve confirmed academic tasks.

    tasks = owned_query(Task).filter_by(
        confirmed=True
    ).all()

    # Retrieve personal study sessions.

    sessions = owned_query(StudySession).all()

    completed_sessions = [

        session for session in sessions

        if session.status == "completed"

    ]

    completed_tasks = [

        task for task in tasks

        if task.completed

    ]

    missed_sessions = [

        session for session in sessions

        if session.status == "missed"

    ]

    # ========================================================
    # STUDY DURATION
    # ========================================================

    total_study_minutes = sum(

        session.actual_minutes or 0

        for session in completed_sessions

    )

    # ========================================================
    # ACADEMIC TASK COMPLETION
    # ========================================================

    task_completion_rate = round(

        len(completed_tasks) / len(tasks) * 100,

        1

    ) if tasks else 0

    # ========================================================
    # QUIZ PERFORMANCE
    # ========================================================

    attempts = owned_query(QuizAttempt).filter(

        QuizAttempt.status == "completed",

        QuizAttempt.score.isnot(None)

    ).order_by(

        QuizAttempt.submitted_at.desc(),

        QuizAttempt.id.desc()

    ).all()

    average_score = round(

        sum(float(attempt.score) for attempt in attempts)

        / len(attempts),

        1

    ) if attempts else None

    passed_attempts = sum(

        1 for attempt in attempts

        if attempt.passed

    )

    pass_rate = round(

        passed_attempts / len(attempts) * 100,

        1

    ) if attempts else None

    # ========================================================
    # INDIVIDUAL COURSE PERFORMANCE
    # ========================================================

    course_statistics = []

    for course in courses:

        course_tasks = [

            task for task in tasks

            if task.course_id == course.id

        ]

        course_completed = [

            task for task in course_tasks

            if task.completed

        ]

        course_sessions = [

            session for session in completed_sessions

            if session.task is not None

            and session.task.course_id == course.id

        ]

        study_minutes = sum(

            session.actual_minutes or 0

            for session in course_sessions

        )

        completion_rate = round(

            len(course_completed)

            / len(course_tasks) * 100,

            1

        ) if course_tasks else 0

        course_statistics.append({

            "name": course.name,

            "code": course.code,

            "total_tasks": len(course_tasks),

            "completed_tasks": len(course_completed),

            "study_minutes": study_minutes,

            "study_hours": round(study_minutes / 60, 1),

            "completion_rate": completion_rate

        })

    # ========================================================
    # SEVEN-DAY STUDY ACTIVITY
    # ========================================================

    today = datetime.now(timezone.utc).date()

    daily_minutes = {

        today - timedelta(days=index): 0

        for index in range(6, -1, -1)

    }

    completed_ids = {

        session.id for session in completed_sessions

    }

    # Retrieve only the user's completed focus records.

    focus_records = []

    if completed_ids:

        focus_records = owned_query(FocusSession).filter(

            FocusSession.completed.is_(True),

            FocusSession.study_session_id.in_(
                completed_ids
            )

        ).order_by(

            FocusSession.id.desc()

        ).all()

    processed_sessions = set()

    for focus in focus_records:

        if focus.study_session_id in processed_sessions:

            continue

        if focus.ended_at is None:

            continue

        processed_sessions.add(
            focus.study_session_id
        )

        ended_at = focus.ended_at

        if ended_at.tzinfo is not None:

            ended_at = ended_at.astimezone(
                timezone.utc
            )

        day = ended_at.date()

        if day in daily_minutes:

            daily_minutes[day] += (

                focus.focused_seconds or 0

            ) // 60

    maximum_minutes = max(

        daily_minutes.values(),

        default=0

    )

    weekly_activity = []

    for day, minutes in daily_minutes.items():

        weekly_activity.append({

            "date": day.isoformat(),

            "label": day.strftime("%a, %b %d"),

            "minutes": minutes,

            "bar_percentage": (

                round(
                    minutes / maximum_minutes * 100,
                    1
                )

                if maximum_minutes > 0

                else 0

            )

        })

    # ========================================================
    # AI WEAK-CONCEPT IDENTIFICATION
    # ========================================================

    topic_ids = {

        attempt.quiz.topic_id

        for attempt in attempts

        if attempt.quiz is not None

    }

    weak_concepts = []

    for topic_id in topic_ids:

        performance = get_topic_performance(
            topic_id
        )

        for concept in performance["weak_topics"]:

            weak_concepts.append({

                "topic_id": topic_id,

                "concept": concept["concept"],

                "accuracy": concept["accuracy"],

                "priority": concept["revision_priority"],

                "recommended_minutes": concept[
                    "recommended_minutes"
                ]

            })

    weak_concepts.sort(

        key=lambda item: item["priority"],

        reverse=True

    )

    # ========================================================
    # RECENT QUIZ RESULTS
    # ========================================================

    recent_quizzes = []

    for attempt in attempts[:5]:

        recent_quizzes.append({

            "attempt_id": attempt.id,

            "title": attempt.quiz.title,

            "score": float(attempt.score),

            "passed": attempt.passed

        })

    # ========================================================
    # RETURN PERSONAL ANALYTICS
    # ========================================================

    return {

        "total_courses": len(courses),

        "total_tasks": len(tasks),

        "completed_tasks": len(completed_tasks),

        "task_completion_rate": task_completion_rate,

        "total_sessions": len(sessions),

        "completed_sessions": len(completed_sessions),

        "missed_sessions": len(missed_sessions),

        "total_study_minutes": total_study_minutes,

        "total_study_hours": round(
            total_study_minutes / 60,
            1
        ),

        "weekly_study_minutes": sum(
            daily_minutes.values()
        ),

        "total_quiz_attempts": len(attempts),

        "average_quiz_score": average_score,

        "quiz_pass_rate": pass_rate,

        "total_weak_concepts": len(weak_concepts),

        "weak_concepts": weak_concepts[:10],

        "course_statistics": course_statistics,

        "weekly_activity": weekly_activity,

        "recent_quizzes": recent_quizzes

    }