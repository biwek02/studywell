from datetime import datetime

from app.extensions import db

from app.models import StudySession

from app.ownership.service import (
    owned_query
)

from app.ai_engine.reschedule_engine import (
    analyze_missed_sessions
)

from app.services.schedule_service import (
    create_study_schedule
)


# ============================================================
# GET CURRENT USER'S SESSION DATA
# ============================================================

def get_session_data():

    sessions = owned_query(
        StudySession
    ).all()

    return [

        {

            "id": session.id,

            "task_id": session.task_id,

            "start_time": session.start_time,

            "end_time": session.end_time,

            "planned_minutes": session.planned_minutes,

            "actual_minutes": session.actual_minutes or 0,

            "status": session.status

        }

        for session in sessions

    ]


# ============================================================
# IDENTIFY MISSED STUDY SESSIONS
# ============================================================

def check_missed_sessions():

    sessions = get_session_data()

    return analyze_missed_sessions(

        sessions,

        now=datetime.now()

    )


# ============================================================
# AUTOMATIC PERSONAL RESCHEDULING
# ============================================================

def automatically_reschedule(
    days=7,
    session_minutes=50,
    break_minutes=10,
    max_daily_minutes=240
):

    analysis = check_missed_sessions()

    if not analysis["requires_rescheduling"]:

        return {

            "rescheduled": False,

            "message": "No missed sessions detected.",

            "missed_sessions": 0,

            "unfinished_minutes": 0

        }

    try:

        # Update ONLY the current student's sessions.

        missed_sessions = owned_query(
            StudySession
        ).filter(

            StudySession.id.in_(
                analysis["missed_session_ids"]
            ),

            StudySession.status == "pending"

        ).all()

        for session in missed_sessions:

            session.status = "missed"

        db.session.flush()

        # Regenerate the current student's schedule.

        result = create_study_schedule(

            days=days,

            session_minutes=session_minutes,

            break_minutes=break_minutes,

            max_daily_minutes=max_daily_minutes

        )

        return {

            "rescheduled": True,

            "message": "Study schedule regenerated.",

            "missed_sessions": len(missed_sessions),

            "unfinished_minutes": (
                analysis["total_unfinished_minutes"]
            ),

            "schedule": result

        }

    except Exception:

        db.session.rollback()

        raise