from urllib.parse import urlsplit

from app.extensions import db

from app.models import (
    FocusSession,
    StudySession
)

from app.rewards.models import RewardPreference

from app.ownership.service import (
    owned_query,
    assign_ownership
)


ALLOWED_REWARD_TYPES = {

    "youtube",

    "game",

    "music",

    "entertainment",

    "custom"

}


# ============================================================
# VALIDATE REWARD URL
# ============================================================

def validate_reward_url(url):

    url = str(url or "").strip()

    if not url or len(url) > 2048:

        raise ValueError(
            "Enter a valid reward URL."
        )

    if any(

        character.isspace()

        or ord(character) < 32

        or ord(character) == 127

        or character == "\\"

        for character in url

    ):

        raise ValueError(
            "The reward URL contains invalid characters."
        )

    try:

        parsed = urlsplit(url)

        hostname = parsed.hostname

        # Access the port to validate its format.

        port = parsed.port

    except ValueError:

        raise ValueError(
            "Invalid reward URL."
        )

    if parsed.scheme.lower() != "https":

        raise ValueError(
            "Reward links must use HTTPS."
        )

    if not hostname:

        raise ValueError(
            "A valid website address is required."
        )

    if (
        parsed.username is not None
        or parsed.password is not None
    ):

        raise ValueError(
            "Reward URLs cannot include login credentials."
        )

    return url


# ============================================================
# CREATE PERSONAL REWARD
# ============================================================

def create_reward(name, reward_type, url):

    name = str(name or "").strip()

    if not name or len(name) > 100:

        raise ValueError(
            "Enter a reward name between 1 and 100 characters."
        )

    if reward_type not in ALLOWED_REWARD_TYPES:

        raise ValueError(
            "Invalid reward category."
        )

    url = validate_reward_url(url)

    # Check duplicates only within the current account.

    existing = owned_query(RewardPreference).filter_by(

        url=url,

        is_active=True

    ).first()

    if existing:

        raise ValueError(
            "This reward already exists."
        )

    reward = RewardPreference(

        name=name,

        reward_type=reward_type,

        url=url,

        is_active=True

    )

    # Automatically assign the authenticated owner.

    assign_ownership(reward)

    try:

        db.session.add(reward)

        db.session.commit()

    except Exception:

        db.session.rollback()

        raise

    return reward


# ============================================================
# RETRIEVE PERSONAL REWARDS
# ============================================================

def get_all_rewards():

    return owned_query(RewardPreference).filter_by(

        is_active=True

    ).order_by(

        RewardPreference.created_at.desc()

    ).all()


# ============================================================
# DELETE PERSONAL REWARD
# ============================================================

def delete_reward(reward_id):

    # Only retrieve rewards belonging to the current user.

    reward = owned_query(RewardPreference).filter_by(

        id=reward_id

    ).first()

    if reward is None:

        raise ValueError(
            "Reward not found."
        )

    try:

        # Soft deletion preserves the database record.

        reward.is_active = False

        db.session.commit()

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# VERIFY REWARD ELIGIBILITY
# ============================================================

def is_reward_unlocked(session):

    if session is None:

        return False

    # Verify study session ownership.

    session = owned_query(StudySession).filter_by(

        id=session.id

    ).first()

    if session is None:

        return False

    # Only completed study sessions qualify.

    if session.status != "completed":

        return False

    # Verify actual study duration from the database.

    focus = owned_query(FocusSession).filter(

        FocusSession.study_session_id == session.id,

        FocusSession.completed.is_(True),

        FocusSession.target_seconds > 0,

        FocusSession.focused_seconds >=
        FocusSession.target_seconds

    ).order_by(

        FocusSession.id.desc()

    ).first()

    return focus is not None


# ============================================================
# RETRIEVE SESSION REWARDS
# ============================================================

def get_session_rewards(session):

    if session is None:

        raise ValueError(
            "Study session not found."
        )

    # Verify ownership before returning reward information.

    session = owned_query(StudySession).filter_by(

        id=session.id

    ).first()

    if session is None:

        raise ValueError(
            "Study session not found."
        )

    unlocked = is_reward_unlocked(session)

    return {

        "unlocked": unlocked,

        "rewards": (

            get_all_rewards()

            if unlocked

            else []

        ),

        "session_id": session.id,

        "quiz_required": False

    }