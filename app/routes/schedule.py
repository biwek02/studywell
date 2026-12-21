from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app,
    jsonify
)

from flask_login import login_required

from werkzeug.exceptions import HTTPException

from app.extensions import db

from app.services.schedule_service import (
    create_study_schedule,
    get_study_schedule,
    group_schedule_by_date
)

from app.services.reschedule_service import (
    automatically_reschedule,
    check_missed_sessions
)


schedule_bp = Blueprint(

    "schedule",

    __name__,

    url_prefix="/schedule"

)


# ============================================================
# PERSONAL STUDY SCHEDULE
# ============================================================

@schedule_bp.route("/")
@login_required
def index():

    sessions = get_study_schedule()

    pending = [

        session

        for session in sessions

        if session.status == "pending"

    ]

    total_minutes = sum(

        session.planned_minutes

        for session in pending

    )

    return render_template(

        "schedule/index.html",

        grouped=group_schedule_by_date(sessions),

        total_sessions=len(pending),

        total_minutes=total_minutes,

        total_hours=round(total_minutes / 60, 1)

    )


# ============================================================
# GENERATE PERSONALIZED AI SCHEDULE
# ============================================================

@schedule_bp.route(
    "/generate",
    methods=["POST"]
)
@login_required
def generate():

    try:

        days = int(
            request.form.get("days", 7)
        )

        session_minutes = int(
            request.form.get("session_minutes", 50)
        )

        break_minutes = int(
            request.form.get("break_minutes", 10)
        )

        max_daily_minutes = int(
            request.form.get("max_daily_minutes", 240)
        )

        result = create_study_schedule(

            days=days,

            session_minutes=session_minutes,

            break_minutes=break_minutes,

            max_daily_minutes=max_daily_minutes

        )

        if result["total_sessions"] > 0:

            flash(

                f"Generated {result['total_sessions']} "
                f"study sessions covering "
                f"{result['total_minutes']} minutes.",

                "success"

            )

        else:

            flash(

                "No study sessions could be generated. "
                "Review your tasks and availability.",

                "error"

            )

        if result["unscheduled_minutes"] > 0:

            flash(

                f"{result['unscheduled_minutes']} minutes "
                "could not be scheduled. Review your "
                "deadlines or add more availability.",

                "error"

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
            "Schedule generation failed"
        )

        flash(
            "Unable to generate study schedule.",
            "error"
        )

    return redirect(

        url_for("schedule.index")

    )


# ============================================================
# CHECK MISSED STUDY SESSIONS
# ============================================================

@schedule_bp.route(
    "/check-missed",
    methods=["GET"]
)
@login_required
def check_missed():

    analysis = check_missed_sessions()

    return jsonify(analysis)


# ============================================================
# AUTOMATIC SCHEDULE REGENERATION
# ============================================================

@schedule_bp.route(
    "/auto-reschedule",
    methods=["POST"]
)
@login_required
def auto_reschedule():

    try:

        result = automatically_reschedule()

        return jsonify({

            "success": True,

            "rescheduled": result["rescheduled"],

            "message": result["message"],

            "missed_sessions": result["missed_sessions"],

            "unfinished_minutes": result["unfinished_minutes"],

            "unscheduled_minutes": result.get(
                "schedule", {}
            ).get("unscheduled_minutes", 0)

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
            "Automatic rescheduling failed"
        )

        return jsonify({

            "success": False,

            "error": "Unable to update your study schedule."

        }), 500