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

from app.models import Course

from app.ownership.service import (
    get_owned_or_404
)

from app.services.course_service import (
    get_all_courses,
    create_course,
    update_course,
    delete_course
)


courses_bp = Blueprint(
    "courses",
    __name__,
    url_prefix="/courses"
)


@courses_bp.route("/")
@login_required
def index():

    return render_template(
        "courses/index.html",
        courses=get_all_courses()
    )


@courses_bp.route(
    "/add",
    methods=["GET", "POST"]
)
@login_required
def add():

    if request.method == "POST":

        try:

            create_course(request.form)

            flash(
                "Course added successfully.",
                "success"
            )

            return redirect(
                url_for("courses.index")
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
                "Course creation failed"
            )

            flash(
                "Unable to create course.",
                "error"
            )

    return render_template(
        "courses/form.html",
        course=None
    )


@courses_bp.route(
    "/<int:course_id>/edit",
    methods=["GET", "POST"]
)
@login_required
def edit(course_id):

    course = get_owned_or_404(
        Course,
        course_id
    )

    if request.method == "POST":

        try:

            update_course(
                course,
                request.form
            )

            flash(
                "Course updated successfully.",
                "success"
            )

            return redirect(
                url_for("courses.index")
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
                "Course update failed"
            )

            flash(
                "Unable to update course.",
                "error"
            )

    return render_template(
        "courses/form.html",
        course=course
    )


@courses_bp.route(
    "/<int:course_id>/delete",
    methods=["POST"]
)
@login_required
def delete(course_id):

    course = get_owned_or_404(
        Course,
        course_id
    )

    try:

        delete_course(course)

        flash(
            "Course deleted successfully.",
            "success"
        )

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Course deletion failed"
        )

        flash(
            "Unable to delete course.",
            "error"
        )

    return redirect(
        url_for("courses.index")
    )