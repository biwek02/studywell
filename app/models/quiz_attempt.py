from datetime import datetime, timezone

from app.extensions import db


# ============================================================
# STUDYAI — QUIZ ATTEMPT MODEL
# ============================================================

def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


class QuizAttempt(db.Model):

    __tablename__ = "quiz_attempts"

    # ========================================================
    # PRIMARY KEY
    # ========================================================

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # ========================================================
    # QUIZ RELATIONSHIP
    # ========================================================

    quiz_id = db.Column(

        db.Integer,

        db.ForeignKey(
            "quizzes.id",
            ondelete="CASCADE"
        ),

        nullable=False,

        index=True

    )

    attempt_number = db.Column(
        db.Integer,
        nullable=False
    )

    # ========================================================
    # ATTEMPT STATUS
    # ========================================================

    status = db.Column(

        db.String(30),

        nullable=False,

        default="in_progress",

        index=True

    )

    # in_progress
    # completed
    # abandoned

    # ========================================================
    # PERFORMANCE INFORMATION
    # ========================================================

    total_questions = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    correct_answers = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    incorrect_answers = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    unanswered_questions = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    total_points = db.Column(
        db.Float,
        nullable=False,
        default=0.0
    )

    earned_points = db.Column(
        db.Float,
        nullable=False,
        default=0.0
    )

    score = db.Column(
        db.Float,
        nullable=True
    )

    passed = db.Column(
        db.Boolean,
        nullable=True
    )

    # ========================================================
    # TIME TRACKING
    # ========================================================

    started_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    submitted_at = db.Column(
        db.DateTime,
        nullable=True
    )

    time_spent_seconds = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    # ========================================================
    # RELATIONSHIPS
    # ========================================================

    quiz = db.relationship(

        "Quiz",

        back_populates="attempts"

    )

    answers = db.relationship(

        "QuizAnswer",

        back_populates="attempt",

        cascade="all, delete-orphan",

        lazy=True

    )

    # ========================================================
    # DATABASE VALIDATION
    # ========================================================

    __table_args__ = (

        db.UniqueConstraint(

            "quiz_id",

            "attempt_number",

            name="uq_quiz_attempt_number"

        ),

        db.CheckConstraint(

            "attempt_number > 0",

            name="ck_positive_attempt_number"

        ),

        db.CheckConstraint(

            "score IS NULL OR "
            "(score >= 0 AND score <= 100)",

            name="ck_attempt_score"

        ),

        db.CheckConstraint(

            "status IN ("
            "'in_progress',"
            "'completed',"
            "'abandoned'"
            ")",

            name="ck_attempt_status"

        ),

        db.CheckConstraint(

            "time_spent_seconds >= 0",

            name="ck_attempt_time"

        ),

        db.CheckConstraint(

            "total_questions >= 0 AND "
            "correct_answers >= 0 AND "
            "incorrect_answers >= 0 AND "
            "unanswered_questions >= 0",

            name="ck_attempt_counts"

        ),

        db.CheckConstraint(

            "earned_points >= 0 AND "
            "total_points >= 0 AND "
            "earned_points <= total_points",

            name="ck_attempt_points"

        ),

        db.CheckConstraint(

            "status != 'completed' OR "
            "(score IS NOT NULL AND "
            "submitted_at IS NOT NULL AND "
            "passed IS NOT NULL AND "
            "correct_answers + incorrect_answers + "
            "unanswered_questions = total_questions)",

            name="ck_completed_attempt_results"

        ),

    )

    # ========================================================
    # ATTEMPT PROPERTIES
    # ========================================================

    @property
    def is_completed(self):

        return self.status == "completed"

    @property
    def is_in_progress(self):

        return self.status == "in_progress"

    @property
    def is_abandoned(self):

        return self.status == "abandoned"

    @property
    def answered_count(self):

        return sum(

            1

            for answer in self.answers

            if answer.student_answer

            and answer.student_answer.strip()

        )

    @property
    def progress_percentage(self):

        if not self.total_questions:

            return 0

        return min(

            100,

            round(

                self.answered_count
                / self.total_questions * 100,

                2

            )

        )

    @property
    def formatted_time(self):

        seconds = self.time_spent_seconds or 0

        hours = seconds // 3600

        minutes = (seconds % 3600) // 60

        remaining_seconds = seconds % 60

        if hours > 0:

            return (

                f"{hours:02d}:"
                f"{minutes:02d}:"
                f"{remaining_seconds:02d}"

            )

        return (

            f"{minutes:02d}:"
            f"{remaining_seconds:02d}"

        )

    @property
    def score_display(self):

        if self.score is None:

            return "Not Assessed"

        return f"{self.score:.2f}%"

    @property
    def performance_label(self):

        if self.score is None:

            return "Not Assessed"

        if self.score >= 90:

            return "Excellent"

        if self.score >= 80:

            return "Good Understanding"

        if self.score >= 70:

            return "Needs Practice"

        if self.score >= 60:

            return "Needs Revision"

        return "Needs Additional Practice"

    def __repr__(self):

        return (

            f"<QuizAttempt "
            f"{self.attempt_number}: "
            f"{self.score_display}>"

        )