from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    jsonify,
    current_app
)

from flask_login import login_required

from werkzeug.exceptions import HTTPException

from app.extensions import db

from app.models import StudySession

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)

from app.services.session_service import (
    start_session,
    pause_session,
    resume_session,
    complete_session,
    mark_session_missed,
    get_session_progress
)

from app.services.quiz_recommendation_service import (
    get_session_quiz_recommendations
)

from app.rewards.service import (
    get_session_rewards
)


sessions_bp = Blueprint(

    "sessions",

    __name__,

    url_prefix="/sessions"

)


# ============================================================
# STUDY SESSION DETAILS
# ============================================================

@sessions_bp.route("/<int:session_id>")
@login_required
def detail(session_id):

    session = get_owned_or_404(

        StudySession,

        session_id

    )

    progress = get_session_progress(session)

    quiz_recommendation = {

        "available": False,

        "message": "",

        "recommendations": []

    }

    session_rewards = {

        "unlocked": False,

        "rewards": [],

        "quiz_required": False,

        "message": ""

    }

    if session.status == "completed":

        # Retrieve optional quiz recommendations.

        try:

            quiz_recommendation = (

                get_session_quiz_recommendations(
                    session
                )

            )

        except HTTPException:

            db.session.rollback()

            raise

        except Exception:

            db.session.rollback()

            current_app.logger.exception(

                "Quiz recommendation failed"

            )

            quiz_recommendation["message"] = (

                "Quiz recommendations are temporarily unavailable."

            )

        # Unlock rewards independently of quizzes.

        try:

            session_rewards = get_session_rewards(

                session

            )

        except HTTPException:

            db.session.rollback()

            raise

        except Exception:

            db.session.rollback()

            current_app.logger.exception(

                "Unable to retrieve study rewards"

            )

            session_rewards["message"] = (

                "Rewards are temporarily unavailable."

            )

    return render_template(

        "focus/session.html",

        session=session,

        progress=progress,

        quiz_recommendation=quiz_recommendation,

        session_rewards=session_rewards

    )


# ============================================================
# GET PERSONAL SESSION PROGRESS
# ============================================================

@sessions_bp.route("/<int:session_id>/progress")
@login_required
def progress(session_id):

    session = get_owned_or_404(

        StudySession,

        session_id

    )

    return jsonify(

        get_session_progress(session)

    )


# ============================================================
# START OWNED STUDY SESSION
# ============================================================

@sessions_bp.route(
    "/<int:session_id>/start",
    methods=["POST"]
)
@login_required
def start(session_id):

    session = get_owned_or_404(

        StudySession,

        session_id

    )

    try:

        start_session(session)

        flash(

            "Study session started.",

            "success"

        )

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "error")

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Unable to start session"

        )

        flash(

            "Unable to start study session.",

            "error"

        )

    return redirect(

        url_for(

            "sessions.detail",

            session_id=session.id

        )

    )


# ============================================================
# PAUSE OWNED STUDY SESSION
# ============================================================

@sessions_bp.route(
    "/<int:session_id>/pause",
    methods=["POST"]
)
@login_required
def pause(session_id):

    session = get_owned_or_404(

        StudySession,

        session_id

    )

    try:

        pause_session(session)

        return jsonify({

            "success": True,

            "progress": get_session_progress(session)

        })

    except ValueError as error:

        db.session.rollback()

        return jsonify({

            "success": False,

            "error": str(error)

        }), 400

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Pause failed"

        )

        return jsonify({

            "success": False,

            "error": "Unable to pause session."

        }), 500


# ============================================================
# RESUME OWNED STUDY SESSION
# ============================================================

@sessions_bp.route(
    "/<int:session_id>/resume",
    methods=["POST"]
)
@login_required
def resume(session_id):

    session = get_owned_or_404(

        StudySession,

        session_id

    )

    try:

        resume_session(session)

        return jsonify({

            "success": True,

            "progress": get_session_progress(session)

        })

    except ValueError as error:

        db.session.rollback()

        return jsonify({

            "success": False,

            "error": str(error)

        }), 400

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Resume failed"

        )

        return jsonify({

            "success": False,

            "error": "Unable to resume session."

        }), 500


# ============================================================
# AUTOMATIC STUDY SESSION COMPLETION
# ============================================================

@sessions_bp.route(
    "/<int:session_id>/complete",
    methods=["POST"]
)
@login_required
def complete(session_id):

    session = get_owned_or_404(

        StudySession,

        session_id

    )

    try:

        completion_url = url_for(

            "sessions.detail",

            session_id=session.id

        )

        # Prevent duplicate completion requests.

        if session.status == "completed":

            return jsonify({

                "success": True,

                "already_completed": True,

                "progress": get_session_progress(session),

                "redirect_url": completion_url

            })

        # Verify required study time on the server.

        progress = get_session_progress(session)

        if progress["remaining_seconds"] > 0:

            return jsonify({

                "success": False,

                "error": "Required study time is not finished.",

                "progress": progress

            }), 400

        # Complete session and update academic progress.

        result = complete_session(session)

        return jsonify({

            "success": True,

            "message": "Study session completed automatically.",

            "result": result,

            "progress": get_session_progress(session),

            "redirect_url": completion_url

        })

    except ValueError as error:

        db.session.rollback()

        return jsonify({

            "success": False,

            "error": str(error)

        }), 400

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Session completion failed"

        )

        return jsonify({

            "success": False,

            "error": "Unable to complete session."

        }), 500


# ============================================================
# MARK OWNED SESSION AS MISSED
# ============================================================

@sessions_bp.route(
    "/<int:session_id>/missed",
    methods=["POST"]
)
@login_required
def missed(session_id):

    session = get_owned_or_404(

        StudySession,

        session_id

    )

    try:

        mark_session_missed(session)

        flash(

            "Session marked missed.",

            "success"

        )

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "error")

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Unable to mark missed session"

        )

        flash(

            "Unable to update session.",

            "error"

        )

    return redirect(

        url_for("schedule.index")

    )

@sessions_bp.get("/focus")
@login_required
def focus():
    active = owned_query(StudySession).filter(
        StudySession.status.in_(["in_progress", "paused", "active"])
    ).first()
    if active:
        return redirect(url_for("sessions.detail", session_id=active.id))
    pending = owned_query(StudySession).filter(
        StudySession.status == "pending",
        StudySession.task.has(completed=False, confirmed=True),
    ).order_by(StudySession.start_time).all()
    return render_template("focus/index.html", pending=pending)
