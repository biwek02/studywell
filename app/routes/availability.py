from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app
)

from flask_login import login_required

from werkzeug.exceptions import HTTPException

from app.extensions import db

from app.models import Availability

from app.ownership.service import (
    get_owned_or_404
)

from app.services.availability_service import (
    DAYS,
    get_all_availability,
    create_availability,
    update_availability,
    delete_availability,
    calculate_weekly_minutes,
    calculate_slot_minutes
)


availability_bp = Blueprint(

    "availability",

    __name__,

    url_prefix="/availability"

)


# ============================================================
# PERSONAL AVAILABILITY DASHBOARD
# ============================================================

@availability_bp.route("/")
@login_required
def index():

    slots = get_all_availability()

    weekly_minutes = calculate_weekly_minutes(
        slots
    )

    weekly = {

        day: [] for day in range(7)

    }

    for slot in slots:

        if slot.is_active:

            weekly[slot.day_of_week].append(slot)

    return render_template(

        "availability/index.html",

        weekly=weekly,

        days=DAYS,

        weekly_minutes=weekly_minutes,

        weekly_hours=round(
            weekly_minutes / 60,
            1
        ),

        total_slots=sum(
            len(items)
            for items in weekly.values()
        ),

        active_days=sum(
            bool(items)
            for items in weekly.values()
        ),

        calculate_slot_minutes=calculate_slot_minutes

    )


# ============================================================
# ADD AVAILABILITY
# ============================================================

@availability_bp.route(
    "/add",
    methods=["GET", "POST"]
)
@login_required
def add():

    if request.method == "POST":

        try:

            create_availability(request.form)

            flash(
                "Study availability added.",
                "success"
            )

            return redirect(
                url_for("availability.index")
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
                "Availability creation failed"
            )

            flash(
                "Unable to save availability.",
                "error"
            )

    return render_template(

        "availability/form.html",

        days=DAYS,

        slot=None

    )


# ============================================================
# EDIT OWNED AVAILABILITY
# ============================================================

@availability_bp.route(
    "/<int:slot_id>/edit",
    methods=["GET", "POST"]
)
@login_required
def edit(slot_id):

    slot = get_owned_or_404(

        Availability,

        slot_id

    )

    if request.method == "POST":

        try:

            update_availability(
                slot,
                request.form
            )

            flash(
                "Availability updated.",
                "success"
            )

            return redirect(
                url_for("availability.index")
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
                "Availability update failed"
            )

            flash(
                "Unable to update availability.",
                "error"
            )

    return render_template(

        "availability/form.html",

        days=DAYS,

        slot=slot

    )


# ============================================================
# DELETE OWNED AVAILABILITY
# ============================================================

@availability_bp.route(
    "/<int:slot_id>/delete",
    methods=["POST"]
)
@login_required
def delete(slot_id):

    slot = get_owned_or_404(

        Availability,

        slot_id

    )

    try:

        delete_availability(slot)

        flash(
            "Availability removed.",
            "success"
        )

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Availability deletion failed"
        )

        flash(
            "Unable to remove availability.",
            "error"
        )

    return redirect(

        url_for("availability.index")

    )