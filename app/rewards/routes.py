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

from app.models import StudySession

from app.rewards.models import RewardPreference

from app.ownership.service import (
    get_owned_or_404
)

from app.rewards.service import (
    create_reward,
    get_all_rewards,
    delete_reward,
    is_reward_unlocked,
    get_reward_destination,
    get_reading_rewards,
    claim_reading_reward
)


rewards_bp = Blueprint(
    "rewards",
    __name__,
    url_prefix="/rewards"
)


# ============================================================
# REWARD MANAGEMENT PAGE
# ============================================================

@rewards_bp.route("/")
@login_required
def index():

    return render_template(

        "rewards/index.html",

        rewards=get_all_rewards()

    )


# ============================================================
# CREATE REWARD
# ============================================================

@rewards_bp.route(
    "/add",
    methods=["POST"]
)
@login_required
def add():

    try:

        create_reward(

            name=request.form.get("name"),

            reward_type=request.form.get(
                "reward_type",
                "custom"
            ),

            url=request.form.get("url")

        )

        flash(
            "Personal reward added successfully.",
            "success"
        )

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "error")

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Reward creation failed"
        )

        flash(
            "Unable to add reward.",
            "error"
        )

    return redirect(
        url_for("rewards.index")
    )


# ============================================================
# DELETE REWARD
# ============================================================

@rewards_bp.route(
    "/<int:reward_id>/delete",
    methods=["POST"]
)
@login_required
def delete(reward_id):

    reward = get_owned_or_404(
        RewardPreference,
        reward_id
    )

    try:

        delete_reward(reward.id)

        flash(
            "Reward removed successfully.",
            "success"
        )

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "error")

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Reward removal failed"
        )

        flash(
            "Unable to remove reward.",
            "error"
        )

    return redirect(
        url_for("rewards.index")
    )


# ============================================================
# OPEN STUDY SESSION REWARD
# ============================================================

@rewards_bp.route(
    "/session/<int:session_id>/open/<int:reward_id>",
    methods=["POST"]
)
@login_required
def open_reward(session_id, reward_id):

    session = get_owned_or_404(
        StudySession,
        session_id
    )

    reward = get_owned_or_404(
        RewardPreference,
        reward_id
    )

    session_url = url_for(

        "sessions.detail",

        session_id=session.id

    )

    try:

        if not is_reward_unlocked(session):

            flash(
                "Complete your study session to unlock rewards.",
                "error"
            )

            return redirect(session_url)

        if not reward.is_active:

            flash(
                "This reward is no longer available.",
                "error"
            )

            return redirect(session_url)

        destination = get_reward_destination(
            reward
        )

        # Online reward.

        if destination:

            return redirect(
                destination,
                code=303
            )

        # Offline personal activity.

        flash(

            f"Enjoy your reward: {reward.name}!",

            "success"

        )

        return redirect(
            session_url,
            code=303
        )

    except ValueError as error:

        flash(str(error), "error")

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to open study reward"
        )

        flash(
            "Unable to open this reward.",
            "error"
        )

    return redirect(session_url)


# ============================================================
# READING REWARD PAGE
# ============================================================

@rewards_bp.route(
    "/reading/<int:session_id>"
)
@login_required
def reading_rewards(session_id):

    reward_data = get_reading_rewards(
        session_id
    )

    return render_template(

        "rewards/reading_rewards.html",

        reward_data=reward_data

    )


# ============================================================
# REDEEM READING REWARD
# ============================================================

@rewards_bp.route(
    "/reading/<int:session_id>/claim/<int:reward_id>",
    methods=["POST"]
)
@login_required
def redeem_reading_reward(
    session_id,
    reward_id
):

    try:

        reward = get_owned_or_404(
            RewardPreference,
            reward_id
        )

        reward_name = reward.name

        destination = claim_reading_reward(

            session_id,

            reward_id

        )

        if destination:

            return redirect(
                destination,
                code=303
            )

        flash(

            f"Reward claimed! Enjoy: {reward_name}.",

            "success"

        )

        return redirect(

            url_for(

                "rewards.reading_rewards",

                session_id=session_id

            ),

            code=303

        )

    except HTTPException:

        raise

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "error")

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to claim reading reward"
        )

        flash(
            "Unable to claim this reward.",
            "error"
        )

    return redirect(

        url_for(

            "rewards.reading_rewards",

            session_id=session_id

        )

    )