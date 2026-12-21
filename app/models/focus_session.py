from datetime import datetime, timezone
from app.extensions import db


class FocusSession(db.Model):
    __tablename__ = "focus_sessions"

    id = db.Column(db.Integer, primary_key=True)

    study_session_id = db.Column(
        db.Integer,
        db.ForeignKey("study_sessions.id"),
        nullable=True
    )

    started_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    ended_at = db.Column(db.DateTime)

    target_seconds = db.Column(
        db.Integer,
        default=1800
    )

    focused_seconds = db.Column(
        db.Integer,
        default=0
    )

    absent_seconds = db.Column(
        db.Integer,
        default=0
    )

    pause_count = db.Column(
        db.Integer,
        default=0
    )

    camera_enabled = db.Column(
        db.Boolean,
        default=True
    )

    completed = db.Column(
        db.Boolean,
        default=False
    )

    reward_unlocked = db.Column(
        db.Boolean,
        default=False
    )

    study_session = db.relationship(
        "StudySession",
        backref=db.backref(
            "focus_sessions",
            cascade="all, delete-orphan"
        )
    )