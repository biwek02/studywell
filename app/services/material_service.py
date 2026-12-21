from sqlalchemy.exc import IntegrityError

from app.extensions import db

from app.models import (
    Topic,
    StudyMaterial
)

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)

from app.ai_engine.material_extractor import (
    extract_pdf_material,
    extract_manual_notes
)


# ============================================================
# VALIDATE PERSONAL LEARNING TOPIC
# ============================================================

def validate_topic(topic_id):

    return get_owned_or_404(

        Topic,

        topic_id

    )


# ============================================================
# SAVE PERSONAL STUDY MATERIAL
# ============================================================

def save_study_material(
    topic_id,
    title,
    extracted_data
):

    topic = validate_topic(topic_id)

    topic_id = topic.id

    title = (title or "").strip()

    if not title:

        raise ValueError(
            "Material title is required."
        )

    if len(title) > 200:

        raise ValueError(
            "Material title cannot exceed 200 characters."
        )

    # Prevent duplicate content within the owned topic.

    existing_material = owned_query(
        StudyMaterial
    ).filter_by(

        topic_id=topic_id,

        content_hash=extracted_data["content_hash"]

    ).first()

    if existing_material:

        raise ValueError(

            "This study material already exists "

            "under the selected topic."

        )

    try:

        material = StudyMaterial(

            topic_id=topic_id,

            title=title,

            material_type=extracted_data[
                "material_type"
            ],

            original_filename=extracted_data[
                "original_filename"
            ],

            extracted_text=extracted_data[
                "extracted_text"
            ],

            content_hash=extracted_data[
                "content_hash"
            ],

            word_count=extracted_data[
                "word_count"
            ],

            character_count=extracted_data[
                "character_count"
            ],

            reading_minutes=extracted_data[
                "reading_minutes"
            ],

            page_count=extracted_data[
                "page_count"
            ],

            file_size=extracted_data[
                "file_size"
            ],

            processing_status="processed",

            quiz_enabled=True

        )

        db.session.add(material)

        db.session.commit()

        return material

    except IntegrityError as error:

        db.session.rollback()

        raise ValueError(

            "Unable to save material. "

            "Check for duplicate content or "

            "an invalid learning topic."

        ) from error

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# UPLOAD PDF MATERIAL
# ============================================================

def upload_pdf_material(
    topic_id,
    title,
    file
):

    topic = validate_topic(topic_id)

    extracted_data = extract_pdf_material(
        file
    )

    return save_study_material(

        topic_id=topic.id,

        title=title,

        extracted_data=extracted_data

    )


# ============================================================
# ADD PERSONAL MANUAL NOTES
# ============================================================

def add_manual_material(
    topic_id,
    title,
    text
):

    topic = validate_topic(topic_id)

    extracted_data = extract_manual_notes(
        text
    )

    return save_study_material(

        topic_id=topic.id,

        title=title,

        extracted_data=extracted_data

    )


# ============================================================
# GET CURRENT USER'S STUDY MATERIALS
# ============================================================

def get_all_materials():

    return owned_query(StudyMaterial).order_by(

        StudyMaterial.created_at.desc(),

        StudyMaterial.id.desc()

    ).all()


# ============================================================
# GET MATERIALS FOR AN OWNED TOPIC
# ============================================================

def get_topic_materials(topic_id):

    topic = validate_topic(topic_id)

    return owned_query(StudyMaterial).filter_by(

        topic_id=topic.id

    ).order_by(

        StudyMaterial.created_at.desc(),

        StudyMaterial.id.desc()

    ).all()


# ============================================================
# GET INDIVIDUAL OWNED STUDY MATERIAL
# ============================================================

def get_material(material_id):

    return get_owned_or_404(

        StudyMaterial,

        material_id

    )


# ============================================================
# DELETE PERSONAL STUDY MATERIAL
# ============================================================

def delete_material(material_id):

    material = get_material(
        material_id
    )

    try:

        db.session.delete(material)

        db.session.commit()

        return True

    except Exception:

        db.session.rollback()

        raise


# ============================================================
# PERSONAL STUDY MATERIAL STATISTICS
# ============================================================

def get_material_statistics(topic_id=None):

    query = owned_query(
        StudyMaterial
    )

    if topic_id is not None:

        topic = validate_topic(topic_id)

        query = query.filter_by(

            topic_id=topic.id

        )

    total_materials = query.count()

    total_pdfs = query.filter_by(

        material_type="pdf"

    ).count()

    total_notes = query.filter_by(

        material_type="notes"

    ).count()

    totals = query.with_entities(

        db.func.coalesce(

            db.func.sum(
                StudyMaterial.word_count
            ),

            0

        ),

        db.func.coalesce(

            db.func.sum(
                StudyMaterial.reading_minutes
            ),

            0

        ),

        db.func.coalesce(

            db.func.sum(
                StudyMaterial.page_count
            ),

            0

        )

    ).one()

    quiz_ready = query.filter(

        StudyMaterial.processing_status
        == "processed",

        StudyMaterial.quiz_enabled.is_(True),

        StudyMaterial.word_count >= 50

    ).count()

    return {

        "total_materials": total_materials,

        "total_pdfs": total_pdfs,

        "total_notes": total_notes,

        "total_words": int(totals[0]),

        "total_reading_minutes": int(totals[1]),

        "total_pages": int(totals[2]),

        "quiz_ready": quiz_ready

    }


# ============================================================
# PREPARE PERSONAL CONTENT FOR AI QUIZ GENERATION
# ============================================================

def get_topic_quiz_content(
    topic_id,
    max_characters=30000
):

    topic = validate_topic(topic_id)

    if not 1 <= max_characters <= 100000:

        raise ValueError(
            "Invalid quiz content length."
        )

    # Retrieve AI quiz source material belonging
    # only to the current student.

    materials = owned_query(
        StudyMaterial
    ).filter(

        StudyMaterial.topic_id == topic.id,

        StudyMaterial.quiz_enabled.is_(True),

        StudyMaterial.processing_status
        == "processed",

        StudyMaterial.word_count >= 50

    ).order_by(

        StudyMaterial.created_at.desc(),

        StudyMaterial.id.desc()

    ).yield_per(5)

    sections = []

    included_materials = []

    remaining = max_characters

    for material in materials:

        if remaining <= 0:

            break

        separator = "\n\n" if sections else ""

        available = remaining - len(
            separator
        )

        if available <= 0:

            break

        content = (

            material.extracted_text or ""

        )[:available]

        if not content.strip():

            continue

        sections.append(

            separator + content

        )

        included_materials.append(

            material.id

        )

        remaining -= (

            len(separator) + len(content)

        )

    combined_text = "".join(
        sections
    )

    return {

        "topic_id": topic.id,

        "content": combined_text,

        "material_ids": included_materials,

        "material_count": len(
            included_materials
        ),

        "word_count": len(
            combined_text.split()
        ),

        "available": bool(
            combined_text.strip()
        )

    }