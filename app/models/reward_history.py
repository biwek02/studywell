from datetime import datetime, timezone
from app.extensions import db


class RewardHistory(db.Model):
    __tablename__ = "reward_history"

    id = db.Column(db.Integer, primary_key=True)

    reward_id = db.Column(
        db.Integer,
        db.ForeignKey("rewards.id"),
        nullable=False
    )

    focus_session_id = db.Column(
        db.Integer,
        db.ForeignKey("focus_sessions.id"),
        nullable=False,
        unique=True
    )

    unlocked_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    redeemed_at = db.Column(db.DateTime)

    redeemed = db.Column(
        db.Boolean,
        default=False
    )

    reward = db.relationship(
        "Reward",
        backref=db.backref(
            "history",
            cascade="all, delete-orphan"
        )
    )

    focus_session = db.relationship(
        "FocusSession",
        backref=db.backref(
            "reward_history",
            uselist=False,
            cascade="all, delete-orphan"
        )
    )