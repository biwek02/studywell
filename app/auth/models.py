from datetime import datetime, timezone

from flask_login import UserMixin

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from app.extensions import db


class User(UserMixin, db.Model):

    __tablename__ = "users"

    id = db.Column(

        db.Integer,

        primary_key=True

    )

    username = db.Column(

        db.String(32),

        unique=True,

        index=True,

        nullable=False

    )

    display_name = db.Column(

        db.String(100),

        nullable=False

    )

    password_hash = db.Column(

        db.String(512),

        nullable=False

    )

    is_active = db.Column(

        db.Boolean,

        default=True,

        nullable=False

    )

    created_at = db.Column(

        db.DateTime,

        default=lambda: datetime.now(

            timezone.utc

        ).replace(tzinfo=None),

        nullable=False

    )

    last_login = db.Column(

        db.DateTime,

        nullable=True

    )


    def set_password(self, password):

        if not isinstance(password, str):

            raise ValueError(
                "Invalid password."
            )

        if not 15 <= len(password) <= 128:

            raise ValueError(

                "Password must contain between "

                "15 and 128 characters."

            )

        self.password_hash = generate_password_hash(

            password

        )


    def check_password(self, password):

        if not isinstance(password, str):

            return False

        if len(password) > 128:

            return False

        return check_password_hash(

            self.password_hash,

            password

        )


    def __repr__(self):

        return f"<User {self.username}>"


class AccountSecurity(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    recovery_digest = db.Column(db.String(64), unique=True)
    version = db.Column(db.Integer, nullable=False, default=0)
