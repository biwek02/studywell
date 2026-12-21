import re

from datetime import datetime, timezone
from secrets import token_hex

from sqlalchemy.exc import IntegrityError

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from app.extensions import db

from app.auth.models import User


USERNAME_PATTERN = re.compile(
    r"^[a-z0-9_]{3,32}$"
)

DUMMY_PASSWORD_HASH = generate_password_hash(
    token_hex(32)
)


def normalize_username(username):

    return str(username or "").strip().lower()


def create_user(username, display_name, password):

    username = normalize_username(username)

    display_name = str(display_name or "").strip()

    if not USERNAME_PATTERN.fullmatch(username):

        raise ValueError(

            "Username must contain 3 to 32 letters, "

            "numbers or underscores."

        )

    if not display_name or len(display_name) > 100:

        raise ValueError(
            "Enter a valid display name."
        )

    user = User(

        username=username,

        display_name=display_name,

        is_active=True

    )

    user.set_password(password)

    try:

        db.session.add(user)

        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        raise ValueError(
            "Unable to create this account."
        )

    except Exception:

        db.session.rollback()

        raise

    return user


def authenticate_user(username, password):

    username = normalize_username(username)

    if not isinstance(password, str):

        return None

    if len(password) > 128:

        return None

    user = User.query.filter_by(

        username=username

    ).first()

    password_hash = (

        user.password_hash

        if user is not None

        else DUMMY_PASSWORD_HASH

    )

    valid_password = check_password_hash(

        password_hash,

        password

    )

    if (

        user is None

        or not user.is_active

        or not valid_password

    ):

        return None

    return user


def record_login(user):

    user.last_login = datetime.now(

        timezone.utc

    ).replace(tzinfo=None)

    try:

        db.session.commit()

    except Exception:

        db.session.rollback()

        raise