from app.extensions import db


class StudySession(db.Model):
    __tablename__ = "study_sessions"

    id = db.Column(db.Integer, primary_key=True)

    task_id = db.Column(
        db.Integer,
        db.ForeignKey("tasks.id"),
        nullable=False
    )

    start_time = db.Column(
        db.DateTime,
        nullable=False
    )

    end_time = db.Column(
        db.DateTime,
        nullable=False
    )

    planned_minutes = db.Column(
        db.Integer,
        nullable=False
    )

    actual_minutes = db.Column(
        db.Integer,
        default=0
    )

    status = db.Column(
        db.String(30),
        default="pending"
    )

    reschedule_count = db.Column(
        db.Integer,
        default=0
    )

    task = db.relationship(
        "Task",
        backref=db.backref(
            "sessions",
            cascade="all, delete-orphan"
        )
    )