from datetime import datetime, timezone

from app.extensions import db

from app.models import (
    ReadingSession,
    StudyMaterial
)

from app.ownership.service import (
    owned_query,
    get_owned_or_404,
    get_current_owner_id
)


# ============================================================
# UTC TIME
# ============================================================

def utc_now():

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


# ============================================================
# GET READING SESSION
# ============================================================

def get_reading_session(session_id):

    return get_owned_or_404(
        ReadingSession,
        session_id
    )


# ============================================================
# CALCULATE STUDIED TIME
# ============================================================

def calculate_studied_seconds(session, now=None):

    now = now or utc_now()

    studied = max(
        0,
        session.studied_seconds or 0
    )

    if (
        session.status == "in_progress"
        and session.last_resumed_at is not None
    ):

        elapsed = max(

            0,

            int(
                (now - session.last_resumed_at)
                .total_seconds()
            )

        )

        studied += elapsed

    return min(
        session.target_seconds,
        studied
    )


# ============================================================
# START READING SESSION
# ============================================================

def start_reading_session(material_id):

    material = get_owned_or_404(
        StudyMaterial,
        material_id
    )

    now = utc_now()

    session = ReadingSession(

        owner_id=get_current_owner_id(),

        material_id=material.id,

        target_seconds=int(
            max(1, material.reading_minutes or 1) * 60
        ),

        studied_seconds=0,

        status="in_progress",

        started_at=now,

        last_resumed_at=now,

        updated_at=now,

        pause_count=0,

        reward_unlocked=False,

        revision=0

    )

    try:

        db.session.add(session)

        db.session.commit()

        return session

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# SAFE SESSION UPDATE
# ============================================================

def update_reading_session(session, changes):

    session_id = session.id

    current_revision = session.revision

    changes = dict(changes)

    changes["revision"] = current_revision + 1

    changes["updated_at"] = utc_now()

    try:

        updated = owned_query(
            ReadingSession
        ).filter(

            ReadingSession.id == session_id,

            ReadingSession.revision == current_revision

        ).update(

            changes,

            synchronize_session=False

        )

        if updated != 1:

            raise ValueError(
                "Reading session changed. Please retry."
            )

        db.session.commit()

        db.session.expire_all()

        return get_reading_session(
            session_id
        )

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# PAUSE READING
# ============================================================

def pause_reading_session(session_id):

    session = get_reading_session(
        session_id
    )

    if session.status == "paused":

        return session

    if session.status != "in_progress":

        raise ValueError(
            "Only active sessions can be paused."
        )

    studied_seconds = calculate_studied_seconds(
        session
    )

    if studied_seconds >= session.target_seconds:

        return complete_reading_session(
            session.id
        )

    return update_reading_session(

        session,

        {

            "studied_seconds": studied_seconds,

            "status": "paused",

            "last_resumed_at": None,

            "pause_count": session.pause_count + 1

        }

    )


# ============================================================
# RESUME READING
# ============================================================

def resume_reading_session(session_id):

    session = get_reading_session(
        session_id
    )

    if session.status == "in_progress":

        return session

    if session.status != "paused":

        raise ValueError(
            "Only paused sessions can be resumed."
        )

    return update_reading_session(

        session,

        {

            "status": "in_progress",

            "last_resumed_at": utc_now()

        }

    )


# ============================================================
# COMPLETE READING SESSION
# ============================================================

def complete_reading_session(session_id):

    session = get_reading_session(
        session_id
    )

    if session.status == "completed":

        return session

    if session.status not in (
        "in_progress",
        "paused"
    ):

        raise ValueError(
            "This session cannot be completed."
        )

    studied_seconds = calculate_studied_seconds(
        session
    )

    return update_reading_session(

        session,

        {

            "studied_seconds": studied_seconds,

            "status": "completed",

            "completed_at": utc_now(),

            "last_resumed_at": None,

            "reward_unlocked": (

                studied_seconds >= session.target_seconds

            )

        }

    )


# ============================================================
# ABANDON READING SESSION
# ============================================================

def abandon_reading_session(session_id):

    session = get_reading_session(
        session_id
    )

    if session.status in (
        "completed",
        "abandoned"
    ):

        return session

    return update_reading_session(

        session,

        {

            "studied_seconds": calculate_studied_seconds(
                session
            ),

            "status": "abandoned",

            "last_resumed_at": None,

            "reward_unlocked": False

        }

    )


# ============================================================
# REWARD ELIGIBILITY
# ============================================================

def is_reading_reward_unlocked(session_id):

    session = get_reading_session(
        session_id
    )

    return bool(

        session.status == "completed"

        and session.reward_unlocked

        and session.target_seconds > 0

        and session.studied_seconds >=
        session.target_seconds

        and session.reward_claimed_at is None

    )


# ============================================================
# READING PROGRESS
# ============================================================

def get_reading_progress(session):

    studied_seconds = calculate_studied_seconds(
        session
    )

    remaining_seconds = max(

        0,

        session.target_seconds - studied_seconds

    )

    percentage = round(

        studied_seconds
        / session.target_seconds * 100,

        1

    ) if session.target_seconds > 0 else 0

    return {

        "session_id": session.id,

        "material_id": session.material_id,

        "status": session.status,

        "target_seconds": session.target_seconds,

        "studied_seconds": studied_seconds,

        "remaining_seconds": remaining_seconds,

        "percentage": percentage,

        "pause_count": session.pause_count,

        "completed": (
            session.status == "completed"
        ),

        "reward_unlocked": bool(
            session.reward_unlocked
        ),

        "reward_claimed": bool(
            session.reward_claimed_at
        ),

        "reward_available": bool(

            session.status == "completed"

            and session.reward_unlocked

            and session.target_seconds > 0

            and session.studied_seconds >=
            session.target_seconds

            and session.reward_claimed_at is None

        ),

        "quiz_required": False

    }


# ============================================================
# READING HISTORY
# ============================================================

def get_reading_history():

    return owned_query(

        ReadingSession

    ).order_by(

        ReadingSession.started_at.desc(),

        ReadingSession.id.desc()

    ).all()


# ============================================================
# READING STATISTICS
# ============================================================

def get_reading_statistics():

    sessions = owned_query(

        ReadingSession

    ).filter_by(

        status="completed"

    ).all()

    total_seconds = sum(

        session.studied_seconds or 0

        for session in sessions

    )

    return {

        "completed_sessions": len(sessions),

        "total_reading_seconds": total_seconds,

        "total_reading_minutes": round(
            total_seconds / 60,
            2
        ),

        "total_reading_hours": round(
            total_seconds / 3600,
            2
        ),

        "rewards_unlocked": sum(

            bool(session.reward_unlocked)

            for session in sessions

        ),

        "rewards_claimed": sum(

            session.reward_claimed_at is not None

            for session in sessions

        )

    }