from datetime import datetime, timezone

from app.extensions import db


# ============================================================
# STUDY MATERIAL DATABASE MODEL
# ============================================================

class StudyMaterial(db.Model):

    __tablename__ = "study_materials"

    # --------------------------------------------------------
    # PRIMARY KEY
    # --------------------------------------------------------

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # --------------------------------------------------------
    # LEARNING TOPIC RELATIONSHIP
    # --------------------------------------------------------

    topic_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "topics.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    # --------------------------------------------------------
    # MATERIAL INFORMATION
    # --------------------------------------------------------

    title = db.Column(
        db.String(200),
        nullable=False
    )

    material_type = db.Column(
        db.String(30),
        nullable=False,
        default="notes"
    )

    original_filename = db.Column(
        db.String(255),
        nullable=True
    )

    # --------------------------------------------------------
    # EXTRACTED STUDY CONTENT
    # --------------------------------------------------------

    extracted_text = db.Column(
        db.Text,
        nullable=False
    )

    content_hash = db.Column(
        db.String(64),
        nullable=False
    )

    # --------------------------------------------------------
    # CONTENT STATISTICS
    # --------------------------------------------------------

    word_count = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    character_count = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    page_count = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    reading_minutes = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    file_size = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    # --------------------------------------------------------
    # PROCESSING STATUS
    # --------------------------------------------------------

    processing_status = db.Column(
        db.String(30),
        nullable=False,
        default="processed"
    )

    # --------------------------------------------------------
    # QUIZ GENERATION ELIGIBILITY
    # --------------------------------------------------------

    quiz_enabled = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    # --------------------------------------------------------
    # TIMESTAMPS
    # --------------------------------------------------------

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(
            timezone.utc
        )
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(
            timezone.utc
        ),
        onupdate=lambda: datetime.now(
            timezone.utc
        )
    )

    # --------------------------------------------------------
    # DATABASE RELATIONSHIP
    # --------------------------------------------------------

    topic = db.relationship(
        "Topic",
        backref=db.backref(
            "study_materials",
            lazy=True,
            cascade="all, delete-orphan"
        )
    )

    # --------------------------------------------------------
    # PREVENT DUPLICATE STUDY MATERIALS
    # --------------------------------------------------------

    __table_args__ = (

        db.UniqueConstraint(
            "topic_id",
            "content_hash",
            name="uq_topic_material_content"
        ),

    )

    # --------------------------------------------------------
    # MATERIAL PREVIEW
    # --------------------------------------------------------

    @property
    def preview(self):

        if not self.extracted_text:
            return ""

        if len(self.extracted_text) <= 300:
            return self.extracted_text

        return self.extracted_text[:300] + "..."

    # --------------------------------------------------------
    # READABLE FILE SIZE
    # --------------------------------------------------------

    @property
    def formatted_file_size(self):

        size = self.file_size or 0

        if size < 1024:

            return f"{size} B"

        if size < 1024 * 1024:

            return f"{size / 1024:.2f} KB"

        return f"{size / (1024 * 1024):.2f} MB"

    # --------------------------------------------------------
    # MATERIAL TYPE LABEL
    # --------------------------------------------------------

    @property
    def material_label(self):

        labels = {

            "pdf": "PDF Document",

            "notes": "Study Notes"

        }

        return labels.get(
            self.material_type,
            "Study Material"
        )

    # --------------------------------------------------------
    # BASIC QUIZ CONTENT ELIGIBILITY
    # --------------------------------------------------------

    @property
    def ready_for_quiz(self):

        return (

            self.processing_status == "processed"

            and self.quiz_enabled

            and self.word_count >= 50

        )

    # --------------------------------------------------------
    # DATABASE REPRESENTATION
    # --------------------------------------------------------

    def __repr__(self):

        return (
            f"<StudyMaterial "
            f"{self.id}: {self.title}>"
        )