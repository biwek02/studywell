from datetime import datetime, timezone

from app.extensions import db


# ============================================================
# STUDYAI — QUIZ DATABASE MODEL
# ============================================================

def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


class Quiz(db.Model):

    __tablename__ = "quizzes"

    # ========================================================
    # PRIMARY KEY
    # ========================================================

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # ========================================================
    # LEARNING TOPIC
    # ========================================================

    topic_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "topics.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    # ========================================================
    # QUIZ INFORMATION
    # ========================================================

    title = db.Column(
        db.String(250),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    total_questions = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    difficulty = db.Column(
        db.Integer,
        nullable=False,
        default=2
    )

    # ========================================================
    # QUIZ STATUS
    # ========================================================

    status = db.Column(
        db.String(30),
        nullable=False,
        default="available",
        index=True
    )

    # available
    # saved
    # in_progress
    # completed
    # skipped
    # archived

    # ========================================================
    # GENERATION INFORMATION
    # ========================================================

    generation_method = db.Column(
        db.String(50),
        nullable=False,
        default="nlp_rule_based"
    )

    source_material_ids = db.Column(
        db.JSON,
        nullable=False,
        default=list
    )

    source_word_count = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    generator_version = db.Column(
        db.String(30),
        nullable=False,
        default="1.0"
    )

    # ========================================================
    # QUIZ SETTINGS
    # ========================================================

    passing_score = db.Column(
        db.Float,
        nullable=False,
        default=80.0
    )

    allow_retake = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    # ========================================================
    # TIMESTAMPS
    # ========================================================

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

    saved_at = db.Column(
        db.DateTime,
        nullable=True
    )

    skipped_at = db.Column(
        db.DateTime,
        nullable=True
    )

    completed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # ========================================================
    # RELATIONSHIPS
    # ========================================================

    topic = db.relationship(

        "Topic",

        backref=db.backref(

            "quizzes",

            lazy=True,

            cascade="all, delete-orphan"

        )

    )

    questions = db.relationship(

        "QuizQuestion",

        back_populates="quiz",

        cascade="all, delete-orphan",

        order_by="QuizQuestion.question_number",

        lazy=True

    )

    attempts = db.relationship(

        "QuizAttempt",

        back_populates="quiz",

        cascade="all, delete-orphan",

        order_by="QuizAttempt.attempt_number",

        lazy=True

    )

    # ========================================================
    # DATABASE VALIDATION
    # ========================================================

    __table_args__ = (

        db.CheckConstraint(

            "total_questions >= 0",

            name="ck_quiz_total_questions"

        ),

        db.CheckConstraint(

            "difficulty >= 1 AND difficulty <= 5",

            name="ck_quiz_difficulty"

        ),

        db.CheckConstraint(

            "passing_score >= 0 AND passing_score <= 100",

            name="ck_quiz_passing_score"

        ),

        db.CheckConstraint(

            "status IN ("
            "'available',"
            "'saved',"
            "'in_progress',"
            "'completed',"
            "'skipped',"
            "'archived'"
            ")",

            name="ck_quiz_status"

        ),

    )

    # ========================================================
    # OPTIONAL QUIZ POLICY
    # ========================================================

    @property
    def is_required(self):

        return False

    @property
    def affects_reward(self):

        return False

    # ========================================================
    # ATTEMPT STATISTICS
    # ========================================================

    @property
    def completed_attempts(self):

        return [

            attempt

            for attempt in self.attempts

            if attempt.status == "completed"

            and attempt.score is not None

        ]

    @property
    def attempt_count(self):

        return len(
            self.completed_attempts
        )

    @property
    def best_score(self):

        scores = [

            attempt.score

            for attempt in self.completed_attempts

        ]

        if not scores:

            return None

        return max(scores)

    @property
    def latest_score(self):

        attempts = self.completed_attempts

        if not attempts:

            return None

        latest = max(

            attempts,

            key=lambda attempt: attempt.attempt_number

        )

        return latest.score

    @property
    def average_score(self):

        scores = [

            attempt.score

            for attempt in self.completed_attempts

        ]

        if not scores:

            return None

        return round(

            sum(scores) / len(scores),

            2

        )

    # ========================================================
    # QUIZ STATUS PROPERTIES
    # ========================================================

    @property
    def is_completed(self):

        return self.status == "completed"

    @property
    def is_skipped(self):

        return self.status == "skipped"

    @property
    def is_saved(self):

        return self.status == "saved"

    @property
    def is_assessed(self):

        return self.attempt_count > 0

    @property
    def can_retake(self):

        return (

            self.allow_retake

            and self.attempt_count > 0

            and self.status not in (
                "archived",
                "in_progress"
            )

        )

    @property
    def difficulty_label(self):

        labels = {

            1: "Very Easy",

            2: "Easy",

            3: "Moderate",

            4: "Hard",

            5: "Advanced"

        }

        return labels.get(
            self.difficulty,
            "Unknown"
        )

    @property
    def performance_status(self):

        score = self.latest_score

        if score is None:

            return "Not Assessed"

        if score >= 90:

            return "Excellent"

        if score >= 80:

            return "Good Understanding"

        if score >= 70:

            return "Needs Practice"

        if score >= 60:

            return "Needs Revision"

        return "Needs Additional Practice"

    def __repr__(self):

        return (

            f"<Quiz {self.id}: "
            f"{self.title}>"

        )