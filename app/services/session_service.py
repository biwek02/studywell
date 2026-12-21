from datetime import datetime, timezone

from app.extensions import db

from app.models import (
    StudySession,
    FocusSession
)

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)

from app.services.priority_service import (
    calculate_task_priority
)

from app.services.topic_sync_service import (
    synchronize_task_topic
)


# ============================================================
# TIME MANAGEMENT
# ============================================================

def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


# ============================================================
# GET CURRENT FOCUS SESSION
# ============================================================

def get_current_focus(study_session_id):

    return owned_query(FocusSession).filter_by(

        study_session_id=study_session_id,

        completed=False

    ).order_by(

        FocusSession.id.desc()

    ).first()


# ============================================================
# GET COMPLETED FOCUS SESSION
# ============================================================

def get_completed_focus(study_session_id):

    return owned_query(FocusSession).filter_by(

        study_session_id=study_session_id,

        completed=True

    ).order_by(

        FocusSession.id.desc()

    ).first()


# ============================================================
# CALCULATE ACTUAL FOCUSED SECONDS
# ============================================================

def get_focused_seconds(session, focus):

    if focus is None:

        return 0

    if focus.study_session_id != session.id:

        raise ValueError(
            "Focus session mismatch."
        )

    seconds = focus.focused_seconds or 0

    if session.status == "in_progress":

        if focus.started_at is None:

            raise ValueError(
                "Focus start time is missing."
            )

        elapsed = max(

            0,

            int(
                (utc_now() - focus.started_at)
                .total_seconds()
            )

        )

        seconds += elapsed

    return min(

        max(0, seconds),

        focus.target_seconds

    )


# ============================================================
# START STUDY SESSION
# ============================================================

def start_session(session):

    session = get_owned_or_404(

        StudySession,

        session.id

    )

    if session.status != "pending":

        raise ValueError(
            "Only pending sessions can be started."
        )

    if session.task is None:

        raise ValueError(
            "Academic task not found."
        )

    if session.task.completed:

        raise ValueError(
            "This academic task is already completed."
        )

    if (

        not session.planned_minutes

        or session.planned_minutes <= 0

    ):

        raise ValueError(
            "Study duration must be greater than zero."
        )

    # Prevent multiple active sessions for this user only.

    active_session = owned_query(
        StudySession
    ).filter(

        StudySession.status.in_([

            "in_progress",

            "active",

            "paused"

        ])

    ).first()

    if active_session:

        raise ValueError(
            "Finish your existing study session first."
        )

    existing_focus = get_current_focus(
        session.id
    )

    if existing_focus:

        raise ValueError(
            "An unfinished focus session already exists."
        )

    try:

        focus = FocusSession(

            study_session_id=session.id,

            started_at=utc_now(),

            target_seconds=session.planned_minutes * 60,

            focused_seconds=0,

            absent_seconds=0,

            pause_count=0,

            camera_enabled=False,

            completed=False,

            reward_unlocked=False

        )

        session.status = "in_progress"

        db.session.add(focus)

        db.session.commit()

        return focus

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# PAUSE STUDY SESSION
# ============================================================

def pause_session(session):

    session = get_owned_or_404(

        StudySession,

        session.id

    )

    if session.status != "in_progress":

        raise ValueError(
            "This session is not currently running."
        )

    focus = get_current_focus(session.id)

    if focus is None:

        raise ValueError(
            "Focus session not found."
        )

    try:

        focus.focused_seconds = get_focused_seconds(

            session,

            focus

        )

        focus.pause_count = (

            (focus.pause_count or 0) + 1

        )

        session.status = "paused"

        db.session.commit()

        return focus

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# RESUME STUDY SESSION
# ============================================================

def resume_session(session):

    session = get_owned_or_404(

        StudySession,

        session.id

    )

    if session.status != "paused":

        raise ValueError(
            "Only paused sessions can be resumed."
        )

    focus = get_current_focus(session.id)

    if focus is None:

        raise ValueError(
            "Focus session not found."
        )

    try:

        # Preserve previously earned study time.

        focus.started_at = utc_now()

        session.status = "in_progress"

        db.session.commit()

        return focus

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# BUILD COMPLETION RESPONSE
# ============================================================

def build_completion_result(
    session,
    focus=None,
    topic_result=None,
    already_completed=False
):

    task = session.task

    actual_minutes = session.actual_minutes or 0

    if focus is not None:

        focused_seconds = (

            focus.focused_seconds or 0

        )

        reward_unlocked = bool(

            focus.reward_unlocked

        )

    else:

        focused_seconds = actual_minutes * 60

        reward_unlocked = False

    return {

        "session_id": session.id,

        "actual_minutes": actual_minutes,

        "focused_seconds": focused_seconds,

        "task_completed": task.completed,

        "remaining_minutes": task.remaining_minutes,

        "priority": task.priority,

        "session_completed": True,

        "already_completed": already_completed,

        "reward_unlocked": reward_unlocked,

        "quiz_required": False,

        "topic_result": topic_result,

        "topic_synchronized": bool(

            topic_result

            and topic_result.get("success")

        ),

        "topic_completed": bool(

            topic_result

            and topic_result.get("completed")

        )

    }


# ============================================================
# AUTOMATIC SESSION COMPLETION
# ============================================================

def complete_session(session):

    session = get_owned_or_404(

        StudySession,

        session.id

    )

    # Prevent repeated completion credit.

    if session.status == "completed":

        completed_focus = get_completed_focus(
            session.id
        )

        return build_completion_result(

            session=session,

            focus=completed_focus,

            already_completed=True

        )

    # Validate current session status.

    if session.status not in (

        "in_progress",

        "paused"

    ):

        raise ValueError(
            "Start the session before completing it."
        )

    if session.task is None:

        raise ValueError(
            "Academic task not found."
        )

    focus = get_current_focus(session.id)

    if focus is None:

        db.session.refresh(session)

        if session.status == "completed":

            completed_focus = get_completed_focus(
                session.id
            )

            return build_completion_result(

                session=session,

                focus=completed_focus,

                already_completed=True

            )

        raise ValueError(
            "Focus session not found."
        )

    # Calculate actual focused time.

    seconds = get_focused_seconds(

        session,

        focus

    )

    if focus.target_seconds <= 0:

        raise ValueError(
            "Invalid study session duration."
        )

    # Prevent early study completion.

    if seconds < focus.target_seconds:

        remaining = focus.target_seconds - seconds

        minutes_left = remaining // 60

        seconds_left = remaining % 60

        raise ValueError(

            "Study session is not finished. "

            f"{minutes_left} minutes and "

            f"{seconds_left} seconds remaining."

        )

    try:

        # Claim completion only once for the owned session.

        updated_rows = owned_query(
            StudySession
        ).filter(

            StudySession.id == session.id,

            StudySession.status.in_([

                "in_progress",

                "paused"

            ])

        ).update(

            {

                StudySession.status: "completed"

            },

            synchronize_session=False

        )

        if updated_rows != 1:

            db.session.rollback()

            db.session.refresh(session)

            if session.status == "completed":

                completed_focus = get_completed_focus(
                    session.id
                )

                return build_completion_result(

                    session=session,

                    focus=completed_focus,

                    already_completed=True

                )

            raise ValueError(

                "Session status changed. "

                "Please refresh the page."

            )

        db.session.refresh(session)

        # Complete focus record.

        focus.focused_seconds = seconds

        focus.ended_at = utc_now()

        focus.completed = True

        # Reward eligibility is independent of quizzes.

        focus.reward_unlocked = True

        # Record actual study duration.

        actual_minutes = seconds // 60

        session.actual_minutes = actual_minutes

        session.status = "completed"

        task = session.task

        # Update academic task progress.

        previous_minutes = (

            task.completed_minutes or 0

        )

        task.completed_minutes = min(

            task.estimated_minutes,

            previous_minutes + actual_minutes

        )

        # Automatically complete academic task.

        if (

            task.completed_minutes

            >= task.estimated_minutes

        ):

            task.completed = True

            # Cancel only this user's unnecessary sessions.

            pending_sessions = owned_query(
                StudySession
            ).filter_by(

                task_id=task.id,

                status="pending"

            ).all()

            for pending in pending_sessions:

                pending.status = "cancelled"

        # Recalculate academic priority.

        priority_result = calculate_task_priority(
            task
        )

        task.priority = priority_result["score"]

        # Flush before synchronizing learning topics.

        db.session.flush()

        topic_result = synchronize_task_topic(
            session.task_id
        )

        # Save session, task and topic together.

        db.session.commit()

        return build_completion_result(

            session=session,

            focus=focus,

            topic_result=topic_result,

            already_completed=False

        )

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# MARK MISSED STUDY SESSION
# ============================================================

def mark_session_missed(session):

    session = get_owned_or_404(

        StudySession,

        session.id

    )

    if session.status != "pending":

        raise ValueError(
            "Only pending sessions can be marked missed."
        )

    if session.end_time > datetime.now():

        raise ValueError(
            "The scheduled session has not ended yet."
        )

    try:

        session.status = "missed"

        db.session.commit()

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# GET LIVE SESSION PROGRESS
# ============================================================

def get_session_progress(session):

    session = get_owned_or_404(

        StudySession,

        session.id

    )

    target = max(

        0,

        (session.planned_minutes or 0) * 60

    )

    focus = None

    # Completed session.

    if session.status == "completed":

        focus = get_completed_focus(
            session.id
        )

        if focus is not None:

            seconds = focus.focused_seconds or 0

            target = focus.target_seconds

        else:

            seconds = (

                session.actual_minutes or 0

            ) * 60

    # Running or paused session.

    elif session.status in (

        "in_progress",

        "paused"

    ):

        focus = get_current_focus(
            session.id
        )

        if focus is not None:

            target = focus.target_seconds

            seconds = get_focused_seconds(

                session,

                focus

            )

        else:

            seconds = 0

    # Pending, missed or cancelled session.

    else:

        seconds = 0

    # Calculate progress.

    seconds = max(

        0,

        min(seconds, target)

    )

    remaining_seconds = max(

        0,

        target - seconds

    )

    percentage = min(

        100,

        round(

            seconds / max(1, target) * 100,

            1

        )

    )

    # Additional session information.

    pause_count = 0

    absent_seconds = 0

    camera_enabled = False

    reward_unlocked = False

    if focus is not None:

        pause_count = focus.pause_count or 0

        absent_seconds = focus.absent_seconds or 0

        camera_enabled = bool(

            focus.camera_enabled

        )

        reward_unlocked = bool(

            focus.reward_unlocked

        )

    # Return live progress.

    return {

        "session_id": session.id,

        "target_seconds": target,

        "focused_seconds": seconds,

        "remaining_seconds": remaining_seconds,

        "percentage": percentage,

        "status": session.status,

        "pause_count": pause_count,

        "absent_seconds": absent_seconds,

        "camera_enabled": camera_enabled,

        "reward_unlocked": reward_unlocked,

        "quiz_required": False,

        "can_complete": (

            remaining_seconds == 0

            and target > 0

            and session.status in (

                "in_progress",

                "paused"

            )

        ),

        "completed": (

            session.status == "completed"

        )

    }