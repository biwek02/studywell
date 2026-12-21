from datetime import datetime, timezone

from app.extensions import db


def utc_now():

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


class ReadingSession(db.Model):

    __tablename__ = "reading_sessions"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    material_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "study_materials.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    target_seconds = db.Column(
        db.Integer,
        nullable=False
    )

    studied_seconds = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="in_progress",
        index=True
    )

    started_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    last_resumed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    completed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now
    )

    pause_count = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    reward_unlocked = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    reward_claimed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    claimed_reward_id = db.Column(
        db.Integer,
        nullable=True
    )

    revision = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    material = db.relationship(
        "StudyMaterial",
        backref=db.backref(
            "reading_sessions",
            cascade="all, delete-orphan"
        )
    )

    __table_args__ = (

        db.CheckConstraint(
            "target_seconds > 0",
            name="check_reading_target_seconds"
        ),

        db.CheckConstraint(
            "studied_seconds >= 0",
            name="check_reading_studied_seconds"
        ),

        db.CheckConstraint(
            "studied_seconds <= target_seconds",
            name="check_reading_duration_limit"
        ),

        db.CheckConstraint(
            "pause_count >= 0",
            name="check_reading_pause_count"
        ),

        db.CheckConstraint(
            "status IN "
            "('in_progress', 'paused', "
            "'completed', 'abandoned')",
            name="check_reading_session_status"
        ),

    )

    @property
    def studied_minutes(self):

        return round(
            self.studied_seconds / 60,
            2
        )

    @property
    def remaining_seconds(self):

        return max(

            0,

            self.target_seconds - self.studied_seconds

        )

    @property
    def progress_percentage(self):

        if self.target_seconds <= 0:

            return 0

        return round(

            min(

                100,

                self.studied_seconds
                / self.target_seconds * 100

            ),

            1

        )

    @property
    def is_completed(self):

        return self.status == "completed"

    @property
    def reward_claimed(self):

        return self.reward_claimed_at is not None

    def __repr__(self):

        return (
            f"<ReadingSession {self.id} "
            f"{self.status}>"
        )