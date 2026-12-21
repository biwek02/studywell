from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app,
    jsonify
)

from flask_login import login_required

from werkzeug.exceptions import HTTPException

from app.extensions import db

from app.models import Course, Topic

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)

from app.services.topic_service import (
    create_topic,
    get_all_topics,
    get_course_topics,
    get_topic_statistics,
    delete_topic
)

from app.services.topic_sync_service import (
    synchronize_all_topics
)

from app.services.topic_import_service import (
    import_confirmed_tasks
)


# ============================================================
# TOPICS BLUEPRINT
# ============================================================

topics_bp = Blueprint(

    "topics",

    __name__,

    url_prefix="/topics"

)


# ============================================================
# PERSONAL LEARNING TOPICS DASHBOARD
# ============================================================

@topics_bp.route("/")
@login_required
def index():

    course_id = request.args.get(

        "course_id",

        type=int

    )

    courses = owned_query(Course).order_by(

        Course.name.asc()

    ).all()

    if course_id is not None:

        get_owned_or_404(

            Course,

            course_id

        )

        topics = get_course_topics(
            course_id
        )

    else:

        topics = get_all_topics()

    statistics = get_topic_statistics(
        course_id
    )

    return render_template(

        "topics/index.html",

        topics=topics,

        courses=courses,

        statistics=statistics,

        selected_course=course_id

    )


# ============================================================
# ADD PERSONAL LEARNING TOPIC
# ============================================================

@topics_bp.route(
    "/add",
    methods=["POST"]
)
@login_required
def add():

    try:

        course_id = int(

            request.form.get("course_id", "")

        )

        get_owned_or_404(

            Course,

            course_id

        )

        title = request.form.get(

            "title",

            ""

        )

        description = request.form.get(

            "description",

            ""

        )

        estimated_minutes = int(

            request.form.get(

                "estimated_minutes",

                30

            )

        )

        difficulty = int(

            request.form.get(

                "difficulty",

                3

            )

        )

        create_topic(

            course_id=course_id,

            title=title,

            description=description,

            estimated_minutes=estimated_minutes,

            difficulty=difficulty

        )

        flash(

            "Learning topic created successfully.",

            "success"

        )

        return redirect(

            url_for(

                "topics.index",

                course_id=course_id

            )

        )

    except (ValueError, TypeError) as error:

        db.session.rollback()

        flash(str(error), "error")

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Unable to create topic."

        )

        flash(

            "Unable to create learning topic.",

            "error"

        )

    return redirect(

        url_for("topics.index")

    )


# ============================================================
# DELETE OWNED TOPIC
# ============================================================

@topics_bp.route(
    "/delete/<int:topic_id>",
    methods=["POST"]
)
@login_required
def remove(topic_id):

    get_owned_or_404(

        Topic,

        topic_id

    )

    try:

        delete_topic(topic_id)

        flash(

            "Topic deleted successfully.",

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

            "Unable to delete topic."

        )

        flash(

            "Unable to delete topic.",

            "error"

        )

    return redirect(

        url_for("topics.index")

    )


# ============================================================
# MANUAL IMPORT OF CONFIRMED TASKS
# ============================================================

@topics_bp.route(
    "/import-tasks",
    methods=["POST"]
)
@login_required
def import_tasks():

    try:

        result = import_confirmed_tasks()

        flash(

            f"{result['created']} new topics imported. "

            f"{result['skipped']} existing topics skipped. "

            f"{result['conflicts']} naming conflicts.",

            "success"

        )

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Topic import failed."

        )

        flash(

            "Unable to import academic tasks.",

            "error"

        )

    return redirect(

        url_for("topics.index")

    )


# ============================================================
# MANUAL TOPIC SYNCHRONIZATION
# ============================================================

@topics_bp.route(
    "/synchronize",
    methods=["POST"]
)
@login_required
def synchronize():

    try:

        results = synchronize_all_topics()

        successful = sum(

            1 for result in results

            if result.get("success")

        )

        completed = sum(

            1 for result in results

            if result.get("newly_completed")

        )

        flash(

            f"{successful} topics synchronized. "

            f"{completed} newly completed.",

            "success"

        )

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Topic synchronization failed."

        )

        flash(

            "Unable to synchronize topics.",

            "error"

        )

    return redirect(

        url_for("topics.index")

    )


# ============================================================
# AUTOMATIC TOPIC IMPORT API
# ============================================================

@topics_bp.route(
    "/auto-import",
    methods=["POST"]
)
@login_required
def auto_import():

    try:

        result = import_confirmed_tasks()

        return jsonify({

            "success": True,

            "created": result["created"],

            "skipped": result["skipped"],

            "conflicts": result["conflicts"]

        })

    except HTTPException:

        db.session.rollback()

        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Automatic topic import failed."

        )

        return jsonify({

            "success": False,

            "error": "Automatic topic import failed."

        }), 500


# ============================================================
# PERSONAL TOPIC STATISTICS API
# ============================================================

@topics_bp.route(
    "/statistics",
    methods=["GET"]
)
@login_required
def statistics():

    course_id = request.args.get(

        "course_id",

        type=int

    )

    result = get_topic_statistics(

        course_id

    )

    return jsonify({

        "success": True,

        "statistics": result

    })