from datetime import datetime, timezone

from app.extensions import db


# ============================================================
# STUDYAI — QUIZ QUESTION MODEL
# ============================================================

class QuizQuestion(db.Model):

    __tablename__ = "quiz_questions"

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

    # ========================================================
    # QUESTION INFORMATION
    # ========================================================

    question_number = db.Column(
        db.Integer,
        nullable=False
    )

    question_type = db.Column(
        db.String(40),
        nullable=False
    )

    question_text = db.Column(
        db.Text,
        nullable=False
    )

    # ========================================================
    # MULTIPLE CHOICE OPTIONS
    # ========================================================

    options = db.Column(
        db.JSON,
        nullable=False,
        default=list
    )

    # ========================================================
    # ANSWER INFORMATION
    # ========================================================

    correct_answer = db.Column(
        db.Text,
        nullable=False
    )

    explanation = db.Column(
        db.Text,
        nullable=False
    )

    # ========================================================
    # LEARNING CONCEPT
    # ========================================================

    concept = db.Column(
        db.String(200),
        nullable=False,
        index=True
    )

    source_sentence = db.Column(
        db.Text,
        nullable=True
    )

    # ========================================================
    # QUESTION SETTINGS
    # ========================================================

    difficulty = db.Column(
        db.Integer,
        nullable=False,
        default=2
    )

    points = db.Column(
        db.Float,
        nullable=False,
        default=1.0
    )

    created_at = db.Column(

        db.DateTime,

        nullable=False,

        default=lambda: datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

    )

    # ========================================================
    # RELATIONSHIPS
    # ========================================================

    quiz = db.relationship(

        "Quiz",

        back_populates="questions"

    )

    answers = db.relationship(

        "QuizAnswer",

        back_populates="question",

        cascade="all, delete-orphan",

        lazy=True

    )

    # ========================================================
    # DATABASE VALIDATION
    # ========================================================

    __table_args__ = (

        db.UniqueConstraint(

            "quiz_id",

            "question_number",

            name="uq_quiz_question_number"

        ),

        db.CheckConstraint(

            "question_number > 0",

            name="ck_positive_question_number"

        ),

        db.CheckConstraint(

            "difficulty >= 1 AND difficulty <= 5",

            name="ck_question_difficulty"

        ),

        db.CheckConstraint(

            "points > 0",

            name="ck_question_points"

        ),

        db.CheckConstraint(

            "question_type IN ("
            "'multiple_choice',"
            "'true_false',"
            "'fill_blank'"
            ")",

            name="ck_question_type"

        ),

    )

    # ========================================================
    # QUESTION PROPERTIES
    # ========================================================

    @property
    def is_multiple_choice(self):

        return self.question_type == "multiple_choice"

    @property
    def is_true_false(self):

        return self.question_type == "true_false"

    @property
    def is_fill_blank(self):

        return self.question_type == "fill_blank"

    @property
    def type_label(self):

        labels = {

            "multiple_choice": "Multiple Choice",

            "true_false": "True or False",

            "fill_blank": "Fill in the Blank"

        }

        return labels.get(

            self.question_type,

            "Other"

        )

    # ========================================================
    # STUDENT-SAFE QUESTION DATA
    # ========================================================

    def to_public_dict(self):

        return {

            "id": self.id,

            "question_number": self.question_number,

            "question_type": self.question_type,

            "question_text": self.question_text,

            "options": self.options,

            "difficulty": self.difficulty,

            "points": self.points

        }

    # ========================================================
    # REVIEW DATA — AFTER SUBMISSION ONLY
    # ========================================================

    def to_review_dict(self):

        return {

            **self.to_public_dict(),

            "correct_answer": self.correct_answer,

            "explanation": self.explanation,

            "concept": self.concept,

            "source_sentence": self.source_sentence

        }

    def __repr__(self):

        return (

            f"<QuizQuestion "
            f"{self.question_number}: "
            f"{self.question_type}>"

        )