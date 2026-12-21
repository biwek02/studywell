from flask import abort

from flask_login import current_user

from sqlalchemy import (
    select,
    and_,
    or_
)

from app.models import (
    Course,
    Availability,
    Syllabus,
    Task,
    Topic,
    StudyMaterial,
    StudySession,
    FocusSession,
    ReadingSession,
    Quiz,
    QuizQuestion,
    QuizAttempt,
    QuizAnswer,
    Reward,
    RewardHistory
)

from app.rewards.models import RewardPreference


# ============================================================
# AUTHENTICATED USER
# ============================================================

def get_current_owner_id():

    if not current_user.is_authenticated:

        abort(401)

    return int(current_user.id)


# ============================================================
# OWNERSHIP CONDITIONS
# ============================================================

def ownership_condition(model, owner_id):

    # Models with direct ownership.

    if model in (

        Course,

        Availability,

        Reward,

        RewardPreference

    ):

        return model.owner_id == owner_id


    # Models belonging to a course.

    if model in (Syllabus, Task):

        return model.course_id.in_(
            owned_ids(Course, owner_id)
        )


    # Learning topics.

    if model is Topic:

        return and_(

            Topic.course_id.in_(
                owned_ids(Course, owner_id)
            ),

            or_(

                Topic.task_id.is_(None),

                Topic.task_id.in_(
                    owned_ids(Task, owner_id)
                )

            )

        )


    # Study materials and quizzes.

    if model in (StudyMaterial, Quiz):

        return model.topic_id.in_(
            owned_ids(Topic, owner_id)
        )


    # Scheduled study sessions.

    if model is StudySession:

        return StudySession.task_id.in_(
            owned_ids(Task, owner_id)
        )


    # Focus and timer sessions.

    if model is FocusSession:

        return FocusSession.study_session_id.in_(
            owned_ids(StudySession, owner_id)
        )


    # Reading sessions.

    if model is ReadingSession:

        return and_(

            ReadingSession.owner_id == owner_id,

            ReadingSession.material_id.in_(

                owned_ids(
                    StudyMaterial,
                    owner_id
                )

            )

        )


    # Quiz questions and attempts.

    if model in (QuizQuestion, QuizAttempt):

        return model.quiz_id.in_(
            owned_ids(Quiz, owner_id)
        )


    # Student quiz answers.

    if model is QuizAnswer:

        return and_(

            QuizAnswer.attempt_id.in_(
                owned_ids(QuizAttempt, owner_id)
            ),

            QuizAnswer.question_id.in_(
                owned_ids(QuizQuestion, owner_id)
            )

        )


    # Reward history.

    if model is RewardHistory:

        return and_(

            RewardHistory.reward_id.in_(
                owned_ids(Reward, owner_id)
            ),

            RewardHistory.focus_session_id.in_(
                owned_ids(FocusSession, owner_id)
            )

        )


    raise ValueError(

        f"Ownership is not configured for {model.__name__}."

    )


# ============================================================
# OWNED RECORD IDS
# ============================================================

def owned_ids(model, owner_id):

    return select(model.id).where(

        ownership_condition(

            model,

            owner_id

        )

    )


# ============================================================
# USER-SPECIFIC DATABASE QUERY
# ============================================================

def owned_query(model):

    owner_id = get_current_owner_id()

    return model.query.filter(

        ownership_condition(

            model,

            owner_id

        )

    )


# ============================================================
# SECURE RECORD RETRIEVAL
# ============================================================

def get_owned_or_404(model, record_id):

    return owned_query(model).filter(

        model.id == record_id

    ).first_or_404()


# ============================================================
# ASSIGN OWNERSHIP TO NEW RECORDS
# ============================================================

def assign_ownership(record):

    if not isinstance(

        record,

        (

            Course,

            Availability,

            Reward,

            RewardPreference

        )

    ):

        raise ValueError(

            "This model does not support direct ownership."

        )

    owner_id = get_current_owner_id()

    existing_owner = record.owner_id

    if (

        existing_owner is not None

        and existing_owner != owner_id

    ):

        abort(403)

    record.owner_id = owner_id

    return record