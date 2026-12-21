import json

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app
)

from flask_login import login_required

from werkzeug.exceptions import HTTPException

from app.extensions import db

from app.models import Course, Syllabus

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)

from app.services.analysis_service import (
    analyze_academic_content
)

from app.services.task_service import (
    save_confirmed_tasks
)

from app.services.syllabus_service import (
    get_all_syllabi,
    upload_syllabus,
    create_text_syllabus,
    delete_syllabus
)


syllabus_bp = Blueprint(

    "syllabus",

    __name__,

    url_prefix="/syllabus"

)


# ============================================================
# LIST OWNED SYLLABI
# ============================================================

@syllabus_bp.route("/")
@login_required
def index():

    return render_template(

        "syllabus/index.html",

        syllabi=get_all_syllabi()

    )


# ============================================================
# UPLOAD PDF OR MANUAL TEXT
# ============================================================

@syllabus_bp.route(
    "/upload",
    methods=["GET", "POST"]
)
@login_required
def upload():

    courses = owned_query(Course).order_by(

        Course.name

    ).all()

    if request.method == "POST":

        try:

            course_id = int(
                request.form.get("course_id", "")
            )

            get_owned_or_404(
                Course,
                course_id
            )

            method = request.form.get(
                "input_method",
                "pdf"
            )

            if method == "pdf":

                syllabus = upload_syllabus(

                    course_id,

                    request.files.get("syllabus")

                )

            elif method == "text":

                syllabus = create_text_syllabus(

                    course_id,

                    request.form.get(
                        "syllabus_text",
                        ""
                    )

                )

            else:

                raise ValueError(
                    "Invalid input method."
                )

            flash(

                "Academic information saved successfully.",

                "success"

            )

            return redirect(

                url_for(

                    "syllabus.detail",

                    syllabus_id=syllabus.id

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

                "Syllabus submission failed"

            )

            flash(

                "Unable to process academic information.",

                "error"

            )

    return render_template(

        "syllabus/upload.html",

        courses=courses

    )


# ============================================================
# SYLLABUS DETAILS
# ============================================================

@syllabus_bp.route("/<int:syllabus_id>")
@login_required
def detail(syllabus_id):

    syllabus = get_owned_or_404(

        Syllabus,

        syllabus_id

    )

    return render_template(

        "syllabus/detail.html",

        syllabus=syllabus

    )


# ============================================================
# DELETE SYLLABUS
# ============================================================

@syllabus_bp.route(
    "/<int:syllabus_id>/delete",
    methods=["POST"]
)
@login_required
def delete(syllabus_id):

    syllabus = get_owned_or_404(

        Syllabus,

        syllabus_id

    )

    try:

        delete_syllabus(syllabus)

        flash(

            "Academic information deleted.",

            "success"

        )

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Syllabus deletion failed"
        )

        flash(
            "Unable to delete academic information.",
            "error"
        )

    return redirect(

        url_for("syllabus.index")

    )


# ============================================================
# AI SYLLABUS ANALYSIS
# ============================================================

@syllabus_bp.route(
    "/<int:syllabus_id>/analyze",
    methods=["GET", "POST"]
)
@login_required
def analyze(syllabus_id):

    syllabus = get_owned_or_404(

        Syllabus,

        syllabus_id

    )

    result = None

    academic_year = None

    try:

        raw_year = request.form.get(

            "academic_year",

            ""

        ).strip()

        if raw_year:

            academic_year = int(raw_year)

            if not 1900 <= academic_year <= 2100:

                raise ValueError(
                    "Invalid academic year."
                )

        result = analyze_academic_content(

            syllabus,

            academic_year

        )

        current_app.logger.info(

            "AI analysis completed for syllabus %s",

            syllabus.id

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
            "AI syllabus analysis failed"
        )

        flash(

            "Unable to analyze academic content.",

            "error"

        )

    return render_template(

        "syllabus/analysis.html",

        syllabus=syllabus,

        result=result,

        academic_year=academic_year or ""

    )


# ============================================================
# CONFIRM EXTRACTED ACADEMIC TASKS
# ============================================================

@syllabus_bp.route(
    "/<int:syllabus_id>/confirm",
    methods=["POST"]
)
@login_required
def confirm(syllabus_id):

    syllabus = get_owned_or_404(

        Syllabus,

        syllabus_id

    )

    get_owned_or_404(

        Course,

        syllabus.course_id

    )

    try:

        raw_tasks = request.form.get(

            "tasks_json",

            "[]"

        )

        task_data = json.loads(raw_tasks)

        if not isinstance(task_data, list):

            raise ValueError(
                "Invalid task data."
            )

        if not task_data:

            raise ValueError(
                "Select at least one task."
            )

        if not all(

            isinstance(task, dict)

            for task in task_data

        ):

            raise ValueError(
                "Invalid task format."
            )

        saved, skipped = save_confirmed_tasks(

            syllabus.course_id,

            task_data

        )

        syllabus.analysis_status = "confirmed"

        db.session.commit()

        flash(

            f"{saved} tasks saved. "
            f"{skipped} duplicates skipped.",

            "success"

        )

        return redirect(

            url_for("tasks.index")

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

            "Task confirmation failed"

        )

        flash(

            "Unable to confirm academic tasks.",

            "error"

        )

    return redirect(

        url_for(

            "syllabus.analyze",

            syllabus_id=syllabus.id

        )

    )