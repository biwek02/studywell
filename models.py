from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

db = SQLAlchemy()


class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(30), nullable=False)
    credits = db.Column(db.Integer, nullable=False)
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


class Syllabus(db.Model):
    __tablename__ = "syllabi"

    id = db.Column(db.Integer, primary_key=True)

    course_id = db.Column(
        db.Integer,
        db.ForeignKey("courses.id"),
        nullable=False
    )

    filename = db.Column(db.String(255), nullable=False)
    extracted_text = db.Column(db.Text)

    uploaded_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)

    course_id = db.Column(
        db.Integer,
        db.ForeignKey("courses.id"),
        nullable=False
    )

    title = db.Column(db.String(200), nullable=False)
    task_type = db.Column(db.String(30), default="study")
    due_date = db.Column(db.DateTime)
    estimated_minutes = db.Column(db.Integer, default=60)
    priority = db.Column(db.Float, default=0)
    completed = db.Column(db.Boolean, default=False)
    confirmed = db.Column(db.Boolean, default=False)


class Availability(db.Model):
    __tablename__ = "availability"

    id = db.Column(db.Integer, primary_key=True)
    day_of_week = db.Column(db.Integer, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)


class StudySession(db.Model):
    __tablename__ = "study_sessions"

    id = db.Column(db.Integer, primary_key=True)

    task_id = db.Column(
        db.Integer,
        db.ForeignKey("tasks.id"),
        nullable=False
    )

    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)

    planned_minutes = db.Column(db.Integer, nullable=False)
    actual_minutes = db.Column(db.Integer, default=0)

    status = db.Column(db.String(30), default="pending")

    task = db.relationship(
        "Task",
        backref=db.backref(
            "sessions",
            cascade="all, delete-orphan"
        )
    )