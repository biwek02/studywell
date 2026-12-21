from datetime import datetime, timezone
from app.extensions import db


class Syllabus(db.Model):
    __tablename__ = "syllabi"

    id = db.Column(db.Integer, primary_key=True)

    course_id = db.Column(
        db.Integer,
        db.ForeignKey("courses.id"),
        nullable=False
    )

    filename = db.Column(
        db.String(255),
        nullable=False
    )

    stored_filename = db.Column(db.String(255))
    extracted_text = db.Column(db.Text)

    analysis_status = db.Column(
        db.String(30),
        default="pending"
    )

    uploaded_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )