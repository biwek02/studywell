from datetime import datetime, timezone

from app.extensions import db


class Topic(db.Model):

    __tablename__ = "topics"

    # ========================================================
    # DATABASE COLUMNS
    # ========================================================

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    course_id = db.Column(
        db.Integer,
        db.ForeignKey("courses.id"),
        nullable=False,
        index=True
    )

    task_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "tasks.id",
            ondelete="SET NULL"
        ),
        nullable=True,
        index=True
    )

    title = db.Column(
        db.String(200),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    estimated_minutes = db.Column(
        db.Integer,
        nullable=False,
        default=30
    )

    completed_minutes = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    difficulty = db.Column(
        db.Integer,
        nullable=False,
        default=3
    )

    completed = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    quiz_score = db.Column(
        db.Float,
        nullable=True
    )

    quiz_attempts = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    revision_recommended = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    source = db.Column(
        db.String(30),
        nullable=False,
        default="manual"
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    completed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # ========================================================
    # DATABASE RELATIONSHIPS
    # ========================================================

    course = db.relationship(

        "Course",

        backref=db.backref(

            "topics",

            cascade="all, delete-orphan"

        )

    )

    task = db.relationship(

        "Task",

        backref=db.backref(

            "topics"

        )

    )

    # ========================================================
    # DATABASE CONSTRAINTS
    # ========================================================

    __table_args__ = (

        db.UniqueConstraint(
            "course_id",
            "title",
            name="uq_course_topic_title"
        ),

        db.CheckConstraint(
            "estimated_minutes > 0",
            name="check_topic_estimated_minutes"
        ),

        db.CheckConstraint(
            "completed_minutes >= 0",
            name="check_topic_completed_minutes"
        ),

        db.CheckConstraint(
            "difficulty BETWEEN 1 AND 5",
            name="check_topic_difficulty"
        ),

        db.CheckConstraint(
            "quiz_score IS NULL OR "
            "(quiz_score >= 0 AND quiz_score <= 100)",
            name="check_topic_quiz_score"
        ),

    )

    # ========================================================
    # STUDY PROGRESS
    # ========================================================

    @property
    def progress_percentage(self):

        if self.estimated_minutes <= 0:

            return 0

        progress = (

            self.completed_minutes

            / self.estimated_minutes

        ) * 100

        return round(

            min(100, progress),

            1

        )

    # ========================================================
    # REMAINING STUDY TIME
    # ========================================================

    @property
    def remaining_minutes(self):

        return max(

            0,

            self.estimated_minutes

            - self.completed_minutes

        )

    # ========================================================
    # STUDY STATUS
    # ========================================================

    @property
    def study_status(self):

        if self.completed:

            return "Completed"

        if self.completed_minutes > 0:

            return "In Progress"

        return "Not Started"

    # ========================================================
    # AI KNOWLEDGE ASSESSMENT
    # ========================================================

    @property
    def knowledge_status(self):

        if self.quiz_score is None:

            return "Not Assessed"

        if self.quiz_score >= 90:

            return "Excellent"

        if self.quiz_score >= 80:

            return "Good"

        if self.quiz_score >= 60:

            return "Needs Practice"

        return "Review Recommended"

    # ========================================================
    # MODEL REPRESENTATION
    # ========================================================

    def __repr__(self):

        return f"<Topic {self.title}>"