from datetime import datetime, timezone

from app.extensions import db


# ============================================================
# STUDYAI — QUIZ ANSWER MODEL
# ============================================================

def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


class QuizAnswer(db.Model):

    __tablename__ = "quiz_answers"

    # ========================================================
    # PRIMARY KEY
    # ========================================================

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # ========================================================
    # ATTEMPT RELATIONSHIP
    # ========================================================

    attempt_id = db.Column(

        db.Integer,

        db.ForeignKey(
            "quiz_attempts.id",
            ondelete="CASCADE"
        ),

        nullable=False,

        index=True

    )

    # ========================================================
    # QUESTION RELATIONSHIP
    # ========================================================

    question_id = db.Column(

        db.Integer,

        db.ForeignKey(
            "quiz_questions.id",
            ondelete="CASCADE"
        ),

        nullable=False,

        index=True

    )

    # ========================================================
    # STUDENT ANSWER
    # ========================================================

    student_answer = db.Column(
        db.Text,
        nullable=True
    )

    normalized_answer = db.Column(
        db.Text,
        nullable=True
    )

    # ========================================================
    # AUTOMATIC EVALUATION
    # ========================================================

    is_correct = db.Column(
        db.Boolean,
        nullable=True
    )

    points_awarded = db.Column(
        db.Float,
        nullable=False,
        default=0.0
    )

    feedback = db.Column(
        db.Text,
        nullable=True
    )

    evaluation_method = db.Column(
        db.String(50),
        nullable=True
    )

    # ========================================================
    # TIME TRACKING
    # ========================================================

    answered_at = db.Column(
        db.DateTime,
        nullable=True
    )

    evaluated_at = db.Column(
        db.DateTime,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now
    )

    # ========================================================
    # RELATIONSHIPS
    # ========================================================

    attempt = db.relationship(

        "QuizAttempt",

        back_populates="answers"

    )

    question = db.relationship(

        "QuizQuestion",

        back_populates="answers"

    )

    # ========================================================
    # DATABASE VALIDATION
    # ========================================================

    __table_args__ = (

        db.UniqueConstraint(

            "attempt_id",

            "question_id",

            name="uq_attempt_question_answer"

        ),

        db.CheckConstraint(

            "points_awarded >= 0",

            name="ck_answer_points_awarded"

        ),

    )

    # ========================================================
    # ANSWER PROPERTIES
    # ========================================================

    @property
    def is_answered(self):

        return bool(

            self.student_answer

            and self.student_answer.strip()

        )

    @property
    def is_evaluated(self):

        return self.evaluated_at is not None

    @property
    def answer_status(self):

        if not self.is_answered:

            return "Unanswered"

        if self.is_correct is None:

            return "Pending Evaluation"

        if self.is_correct:

            return "Correct"

        return "Incorrect"

    @property
    def associated_concept(self):

        if self.question is None:

            return None

        return self.question.concept

    def __repr__(self):

        return (

            f"<QuizAnswer "
            f"{self.id}: "
            f"{self.answer_status}>"

        )