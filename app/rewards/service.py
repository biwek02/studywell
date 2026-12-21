from urllib.parse import urlsplit

from app.extensions import db

from app.models import (
    FocusSession,
    StudySession,
    ReadingSession
)

from app.rewards.models import RewardPreference

from app.ownership.service import (
    owned_query,
    assign_ownership
)

from app.services.reading_session_service import (
    get_reading_session,
    is_reading_reward_unlocked,
    utc_now
)


ALLOWED_REWARD_TYPES = {
    "youtube",
    "game",
    "music",
    "entertainment",
    "break",
    "custom"
}


# ============================================================
# VALIDATE WEBSITE URL
# ============================================================

def validate_reward_url(url):

    url = str(url or "").strip()

    if not url or len(url) > 2048:
        raise ValueError("Enter a valid reward URL.")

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
        port = parsed.port

    except ValueError:
        raise ValueError("Invalid reward URL.")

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
# OPTIONAL REWARD DESTINATION
# ============================================================

def get_reward_destination(reward):

    url = str(reward.url or "").strip()

    if not url:
        return ""

    return validate_reward_url(url)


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
        raise ValueError("Invalid reward category.")

    # URLs are optional for personal activities.

    url = str(url or "").strip()

    if url:
        url = validate_reward_url(url)

    query = owned_query(
        RewardPreference
    ).filter_by(
        is_active=True
    )

    # Check duplicate website rewards by URL.
    # Check personal activities by name.

    if url:

        existing = query.filter_by(
            url=url
        ).first()

    else:

        existing = query.filter(

            RewardPreference.url == "",

            db.func.lower(
                RewardPreference.name
            ) == name.lower()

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

    return owned_query(
        RewardPreference
    ).filter_by(

        is_active=True

    ).order_by(

        RewardPreference.created_at.desc()

    ).all()


# ============================================================
# DELETE PERSONAL REWARD
# ============================================================

def delete_reward(reward_id):

    reward = owned_query(
        RewardPreference
    ).filter_by(
        id=reward_id
    ).first()

    if reward is None:
        raise ValueError("Reward not found.")

    try:

        reward.is_active = False

        db.session.commit()

    except Exception:

        db.session.rollback()
        raise


# ============================================================
# CHECK STUDY REWARD ELIGIBILITY
# ============================================================

def is_reward_unlocked(session):

    if session is None:
        return False

    session = owned_query(
        StudySession
    ).filter_by(
        id=session.id
    ).first()

    if session is None:
        return False

    if session.status != "completed":
        return False

    focus = owned_query(
        FocusSession
    ).filter(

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
# GET STUDY SESSION REWARDS
# ============================================================

def get_session_rewards(session):

    if session is None:
        raise ValueError("Study session not found.")

    session = owned_query(
        StudySession
    ).filter_by(
        id=session.id
    ).first()

    if session is None:
        raise ValueError("Study session not found.")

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


# ============================================================
# GET READING SESSION REWARDS
# ============================================================

def get_reading_rewards(session_id):

    session = get_reading_session(
        session_id
    )

    unlocked = is_reading_reward_unlocked(
        session.id
    )

    claimed_reward = None

    if (
        session.reward_claimed_at is not None
        and session.claimed_reward_id is not None
    ):

        claimed_reward = owned_query(
            RewardPreference
        ).filter_by(

            id=session.claimed_reward_id

        ).first()

    return {

        "session": session,

        "claimed_reward": claimed_reward,

        "unlocked": unlocked,

        "rewards": (
            get_all_rewards()
            if unlocked
            else []
        ),

        "reward_claimed": (
            session.reward_claimed_at is not None
        ),

        "quiz_required": False

    }


# ============================================================
# CLAIM READING REWARD
# ============================================================

def claim_reading_reward(
    session_id,
    reward_id
):

    session = get_reading_session(
        session_id
    )

    if not is_reading_reward_unlocked(
        session.id
    ):

        raise ValueError(
            "This reward is locked or has already been claimed."
        )

    reward = owned_query(
        RewardPreference
    ).filter_by(

        id=reward_id,

        is_active=True

    ).first()

    if reward is None:

        raise ValueError(
            "Reward not found or unavailable."
        )

    destination = get_reward_destination(
        reward
    )

    try:

        updated = owned_query(
            ReadingSession
        ).filter(

            ReadingSession.id == session_id,

            ReadingSession.status == "completed",

            ReadingSession.reward_unlocked.is_(True),

            ReadingSession.target_seconds > 0,

            ReadingSession.studied_seconds >=
            ReadingSession.target_seconds,

            ReadingSession.reward_claimed_at.is_(None)

        ).update(

            {

                "reward_claimed_at": utc_now(),

                "claimed_reward_id": reward.id,

                "revision": ReadingSession.revision + 1

            },

            synchronize_session=False

        )

        if updated != 1:

            raise ValueError(
                "This reward has already been claimed "
                "or is no longer available."
            )

        db.session.commit()

        return destination

    except Exception:

        db.session.rollback()
        raise