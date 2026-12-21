from datetime import datetime, timezone
from app.extensions import db
from app.ownership.models import UserOwnershipMixin


class Course(db.Model, UserOwnershipMixin):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(30), nullable=False)
    credits = db.Column(db.Integer, default=3)
    difficulty = db.Column(db.Integer, default=3)
    color = db.Column(db.String(20), default="#2563eb")

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    syllabi = db.relationship(
        "Syllabus",
        backref="course",
        cascade="all, delete-orphan"
    )

    tasks = db.relationship(
        "Task",
        backref="course",
        cascade="all, delete-orphan"
    )