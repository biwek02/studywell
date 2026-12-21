from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    current_app,
    abort
)

from flask_login import login_required

from werkzeug.exceptions import (
    HTTPException,
    NotFound
)

from app.extensions import db

from app.models import (
    Course,
    Topic,
    StudyMaterial
)

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)

from app.services.material_service import (
    upload_pdf_material,
    add_manual_material,
    get_material,
    delete_material,
    get_material_statistics
)


from app.services.reading_session_service import (
    start_reading_session,
    get_reading_session,
    pause_reading_session,
    resume_reading_session,
    complete_reading_session,
    abandon_reading_session,
    get_reading_progress,
    get_reading_statistics
)


# ============================================================
# STUDY MATERIAL BLUEPRINT
# ============================================================

materials_bp = Blueprint(

    "materials",

    __name__,

    url_prefix="/materials"

)


# ============================================================
# PERSONAL STUDY MATERIAL DASHBOARD
# ============================================================

@materials_bp.route("/")
@login_required
def index():

    course_id = request.args.get(

        "course_id",

        type=int

    )

    topic_id = request.args.get(

        "topic_id",

        type=int

    )

    # Validate selected course.

    if course_id is not None:

        get_owned_or_404(

            Course,

            course_id

        )

    # Validate selected topic.

    if topic_id is not None:

        topic = get_owned_or_404(

            Topic,

            topic_id

        )

        if (

            course_id is not None

            and topic.course_id != course_id

        ):

            abort(404)

    # Retrieve personal courses.

    courses = owned_query(Course).order_by(

        Course.name.asc()

    ).all()

    # Retrieve personal learning topics.

    topic_query = owned_query(Topic)

    if course_id is not None:

        topic_query = topic_query.filter_by(

            course_id=course_id

        )

    topics = topic_query.order_by(

        Topic.title.asc()

    ).all()

    # Retrieve personal study materials.

    material_query = owned_query(
        StudyMaterial
    )

    if course_id is not None:

        material_query = material_query.filter(

            StudyMaterial.topic.has(

                Topic.course_id == course_id

            )

        )

    if topic_id is not None:

        material_query = material_query.filter(

            StudyMaterial.topic_id == topic_id

        )

    materials = material_query.order_by(

        StudyMaterial.created_at.desc(),

        StudyMaterial.id.desc()

    ).all()

    # Calculate personal material statistics.

    statistics = {

        "total_materials": len(materials),

        "total_pdfs": sum(

            1 for material in materials

            if material.material_type == "pdf"

        ),

        "total_notes": sum(

            1 for material in materials

            if material.material_type == "notes"

        ),

        "total_words": sum(

            material.word_count or 0

            for material in materials

        ),

        "total_reading_minutes": sum(

            material.reading_minutes or 0

            for material in materials

        ),

        "total_pages": sum(

            material.page_count or 0

            for material in materials

        ),

        "quiz_ready": sum(

            1 for material in materials

            if material.ready_for_quiz

        )

    }

    return render_template(

        "materials/index.html",

        courses=courses,

        topics=topics,

        materials=materials,

        statistics=statistics,

        selected_course=course_id,

        selected_topic=topic_id

    )


# ============================================================
# UPLOAD PERSONAL PDF DOCUMENT
# ============================================================

@materials_bp.route(
    "/upload",
    methods=["POST"]
)
@login_required
def upload():

    topic_id = request.form.get(

        "topic_id",

        type=int

    )

    title = request.form.get(

        "title",

        ""

    ).strip()

    file = request.files.get("file")

    try:

        if not topic_id:

            raise ValueError(
                "Please select a learning topic."
            )

        get_owned_or_404(

            Topic,

            topic_id

        )

        if not title:

            raise ValueError(
                "Please enter a material title."
            )

        if file is None or not file.filename:

            raise ValueError(
                "Please select a PDF document."
            )

        material = upload_pdf_material(

            topic_id=topic_id,

            title=title,

            file=file

        )

        flash(

            f"PDF uploaded successfully. "

            f"{material.word_count:,} words extracted. "

            f"Estimated reading time: "

            f"{material.reading_minutes} minutes.",

            "success"

        )

        return redirect(

            url_for(

                "materials.index",

                topic_id=topic_id

            )

        )

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "error")

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "PDF upload failed."

        )

        flash(

            "Unable to process the PDF document.",

            "error"

        )

    return redirect(

        url_for("materials.index")

    )


# ============================================================
# ADD PERSONAL MANUAL STUDY NOTES
# ============================================================

@materials_bp.route(
    "/notes",
    methods=["POST"]
)
@login_required
def notes():

    topic_id = request.form.get(

        "topic_id",

        type=int

    )

    title = request.form.get(

        "title",

        ""

    ).strip()

    content = request.form.get(

        "content",

        ""

    )

    try:

        if not topic_id:

            raise ValueError(
                "Please select a learning topic."
            )

        get_owned_or_404(

            Topic,

            topic_id

        )

        if not title:

            raise ValueError(
                "Please enter a note title."
            )

        if not content.strip():

            raise ValueError(
                "Please enter your study notes."
            )

        material = add_manual_material(

            topic_id=topic_id,

            title=title,

            text=content

        )

        flash(

            f"Study notes saved successfully. "

            f"{material.word_count:,} words recorded.",

            "success"

        )

        return redirect(

            url_for(

                "materials.index",

                topic_id=topic_id

            )

        )

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "error")

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Unable to save study notes."

        )

        flash(

            "Unable to save study notes.",

            "error"

        )

    return redirect(

        url_for("materials.index")

    )


# ============================================================
# VIEW OWNED STUDY MATERIAL
# ============================================================

@materials_bp.route(
    "/view/<int:material_id>"
)
@login_required
def view(material_id):

    material = get_material(

        material_id

    )

    return render_template(

        "materials/view.html",

        material=material

    )


# ============================================================
# DELETE OWNED STUDY MATERIAL
# ============================================================

@materials_bp.route(
    "/delete/<int:material_id>",
    methods=["POST"]
)
@login_required
def remove(material_id):

    material = get_owned_or_404(

        StudyMaterial,

        material_id

    )

    try:

        title = material.title

        delete_material(material_id)

        flash(

            f"{title} deleted successfully.",

            "success"

        )

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "error")

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Unable to delete study material."

        )

        flash(

            "Unable to delete study material.",

            "error"

        )

    return redirect(

        url_for("materials.index")

    )


# ============================================================
# ENABLE OR DISABLE OWNED MATERIAL FOR QUIZZES
# ============================================================

@materials_bp.route(
    "/toggle-quiz/<int:material_id>",
    methods=["POST"]
)
@login_required
def toggle_quiz(material_id):

    material = get_owned_or_404(

        StudyMaterial,

        material_id

    )

    try:

        material.quiz_enabled = (

            not material.quiz_enabled

        )

        enabled = material.quiz_enabled

        db.session.commit()

        if enabled:

            flash(

                "Material enabled for optional quizzes.",

                "success"

            )

        else:

            flash(

                "Material excluded from quiz generation.",

                "success"

            )

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "error")

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Unable to update quiz settings."

        )

        flash(

            "Unable to update quiz settings.",

            "error"

        )

    return redirect(

        url_for("materials.index")

    )


# ============================================================
# PERSONAL COURSE TOPIC SELECTION API
# ============================================================

@materials_bp.route(
    "/api/topics/<int:course_id>"
)
@login_required
def course_topics(course_id):

    try:

        course = get_owned_or_404(

            Course,

            course_id

        )

    except NotFound:

        return jsonify({

            "success": False,

            "error": "Course not found."

        }), 404

    topics = owned_query(Topic).filter_by(

        course_id=course.id

    ).order_by(

        Topic.title.asc()

    ).all()

    return jsonify({

        "success": True,

        "course_id": course.id,

        "topics": [

            {

                "id": topic.id,

                "title": topic.title,

                "completed": topic.completed,

                "progress": topic.progress_percentage

            }

            for topic in topics

        ]

    })


# ============================================================
# PERSONAL MATERIAL STATISTICS API
# ============================================================

@materials_bp.route(
    "/api/statistics"
)
@login_required
def statistics():

    topic_id = request.args.get(

        "topic_id",

        type=int

    )

    try:

        result = get_material_statistics(

            topic_id

        )

    except NotFound:

        return jsonify({

            "success": False,

            "error": "Learning topic not found."

        }), 404

    return jsonify({

        "success": True,

        "statistics": result

    })


# ============================================================
# PERSONAL MATERIAL PREVIEW API
# ============================================================

@materials_bp.route(
    "/api/preview/<int:material_id>"
)
@login_required
def preview(material_id):

    try:

        material = get_material(

            material_id

        )

    except NotFound:

        return jsonify({

            "success": False,

            "error": "Study material not found."

        }), 404

    return jsonify({

        "success": True,

        "material": {

            "id": material.id,

            "title": material.title,

            "type": material.material_type,

            "preview": material.preview,

            "word_count": material.word_count,

            "page_count": material.page_count,

            "reading_minutes": material.reading_minutes,

            "quiz_enabled": material.quiz_enabled,

            "ready_for_quiz": material.ready_for_quiz

        }

    })

# ============================================================
# READING SESSION API
# ============================================================

def reading_session_response(session, status_code=200):

    response = jsonify({
        "success": True,
        "progress": get_reading_progress(session)
    })

    response.headers["Cache-Control"] = "no-store"

    return response, status_code


def _reading_action(action, record_id, error_message,
                    success_code=200, conflict_code=409):

    try:

        session = action(record_id)

        return reading_session_response(
            session,
            success_code
        )

    except HTTPException:

        raise

    except ValueError as error:

        db.session.rollback()

        return jsonify({
            "success": False,
            "error": str(error)
        }), conflict_code

    except Exception:

        db.session.rollback()

        current_app.logger.exception(error_message)

        return jsonify({
            "success": False,
            "error": error_message
        }), 500


@materials_bp.route(
    "/<int:material_id>/reading/start",
    methods=["POST"]
)
@login_required
def start_reading(material_id):

    return _reading_action(
        start_reading_session,
        material_id,
        "Unable to start reading session.",
        success_code=201,
        conflict_code=400
    )


@materials_bp.route(
    "/reading/<int:session_id>/progress",
    methods=["GET"]
)
@login_required
def reading_progress(session_id):

    session = get_reading_session(session_id)

    return reading_session_response(session)


@materials_bp.route(
    "/reading/<int:session_id>/pause",
    methods=["POST"]
)
@login_required
def pause_reading(session_id):

    return _reading_action(
        pause_reading_session,
        session_id,
        "Unable to pause reading."
    )


@materials_bp.route(
    "/reading/<int:session_id>/resume",
    methods=["POST"]
)
@login_required
def resume_reading(session_id):

    return _reading_action(
        resume_reading_session,
        session_id,
        "Unable to resume reading."
    )


@materials_bp.route(
    "/reading/<int:session_id>/complete",
    methods=["POST"]
)
@login_required
def complete_reading(session_id):

    return _reading_action(
        complete_reading_session,
        session_id,
        "Unable to complete reading."
    )


@materials_bp.route(
    "/reading/<int:session_id>/abandon",
    methods=["POST"]
)
@login_required
def abandon_reading(session_id):

    return _reading_action(
        abandon_reading_session,
        session_id,
        "Unable to close reading session."
    )


@materials_bp.route(
    "/reading/statistics",
    methods=["GET"]
)
@login_required
def reading_statistics():

    response = jsonify({
        "success": True,
        "statistics": get_reading_statistics()
    })

    response.headers["Cache-Control"] = "no-store"

    return response

