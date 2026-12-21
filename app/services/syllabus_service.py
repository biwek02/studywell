from pathlib import Path
from uuid import uuid4

from flask import current_app

from werkzeug.utils import secure_filename

from app.extensions import db

from app.models import Course, Syllabus

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)


# ============================================================
# GET USER'S SYLLABI
# ============================================================

def get_all_syllabi():

    return owned_query(Syllabus).order_by(

        Syllabus.uploaded_at.desc()

    ).all()


# ============================================================
# VALIDATE COURSE OWNERSHIP
# ============================================================

def validate_course(course_id):

    return get_owned_or_404(
        Course,
        course_id
    )


# ============================================================
# PDF SYLLABUS UPLOAD
# ============================================================

def upload_syllabus(course_id, file):

    course = validate_course(course_id)

    if not file or not file.filename:

        raise ValueError(
            "Please select a PDF file."
        )

    original_name = secure_filename(
        file.filename
    )

    if not original_name.lower().endswith(".pdf"):

        raise ValueError(
            "Only PDF files are allowed."
        )

    if file.stream.read(5) != b"%PDF-":

        raise ValueError(
            "Invalid PDF document."
        )

    file.stream.seek(0)

    upload_folder = Path(
        current_app.config["UPLOAD_FOLDER"]
    )

    upload_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    stored_filename = f"{uuid4().hex}.pdf"

    file_path = upload_folder / stored_filename

    try:

        from app.ai_engine.pdf_extractor import (
            extract_pdf_text
        )

        file.save(file_path)

        extracted_text = extract_pdf_text(
            file_path
        )

        syllabus = Syllabus(

            course_id=course.id,

            filename=original_name,

            stored_filename=stored_filename,

            extracted_text=extracted_text,

            analysis_status="extracted"

        )

        db.session.add(syllabus)

        db.session.commit()

        return syllabus

    except Exception:

        db.session.rollback()

        file_path.unlink(missing_ok=True)

        raise


# ============================================================
# MANUAL TEXT SYLLABUS
# ============================================================

def create_text_syllabus(course_id, text):

    course = validate_course(course_id)

    text = (text or "").strip()

    if len(text) < 10:

        raise ValueError(
            "Please enter at least 10 characters."
        )

    if len(text) > 500000:

        raise ValueError(
            "Academic information is too long."
        )

    syllabus = Syllabus(

        course_id=course.id,

        filename="Manual Text Entry",

        stored_filename=None,

        extracted_text=text,

        analysis_status="extracted"

    )

    try:

        db.session.add(syllabus)

        db.session.commit()

        return syllabus

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# DELETE OWNED SYLLABUS
# ============================================================

def delete_syllabus(syllabus):

    syllabus = get_owned_or_404(
        Syllabus,
        syllabus.id
    )

    stored_filename = syllabus.stored_filename

    try:

        db.session.delete(syllabus)

        db.session.commit()

    except Exception:

        db.session.rollback()

        raise

    if stored_filename:

        upload_folder = Path(
            current_app.config["UPLOAD_FOLDER"]
        ).resolve()

        file_path = (
            upload_folder / stored_filename
        ).resolve()

        if file_path.parent != upload_folder:

            current_app.logger.warning(
                "Invalid syllabus file path."
            )

            return

        try:

            file_path.unlink(missing_ok=True)

        except OSError:

            current_app.logger.exception(
                "Unable to remove stored syllabus file."
            )