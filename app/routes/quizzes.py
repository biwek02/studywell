from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    current_app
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
    Quiz,
    QuizAttempt,
    QuizQuestion
)

from app.ownership.service import (
    owned_query,
    get_owned_or_404
)

from app.services.quiz_generation_service import (
    check_quiz_availability
)

from app.services.quiz_service import (
    create_quiz_for_topic,
    get_quiz,
    get_attempt,
    get_all_quizzes,
    get_topic_quizzes,
    save_quiz_for_later,
    skip_quiz,
    start_quiz_attempt,
    resume_quiz_attempt,
    save_student_answer,
    get_attempt_data,
    abandon_quiz_attempt,
    retake_quiz,
    get_quiz_history,
    get_quiz_statistics,
    archive_quiz,
    restore_quiz
)

from app.services.quiz_submission_service import (
    submit_quiz_attempt,
    get_quiz_results
)

from app.services.revision_task_service import (
    create_revision_tasks
)

from app.services.schedule_service import (
    create_study_schedule
)


# ============================================================
# QUIZ BLUEPRINT
# ============================================================

quizzes_bp = Blueprint(
    "quizzes",
    __name__,
    url_prefix="/quizzes"
)


# ============================================================
# AUTHENTICATION AND OWNERSHIP PROTECTION
# ============================================================

@quizzes_bp.before_request
@login_required
def protect_quiz_routes():

    route_arguments = request.view_args or {}

    protected_models = {
        "quiz_id": Quiz,
        "attempt_id": QuizAttempt,
        "topic_id": Topic,
        "course_id": Course,
        "question_id": QuizQuestion
    }

    for parameter, model in protected_models.items():

        record_id = route_arguments.get(parameter)

        if record_id is not None:

            get_owned_or_404(
                model,
                record_id
            )

    return None


# ============================================================
# RESPONSE HELPERS
# ============================================================

def wants_json():

    return (
        request.is_json
        or request.path.startswith("/quizzes/api/")
        or request.headers.get(
            "X-Requested-With"
        ) == "XMLHttpRequest"
    )


@quizzes_bp.errorhandler(NotFound)
def handle_quiz_not_found(error):

    if wants_json():

        return jsonify({
            "success": False,
            "error": "Quiz resource not found.",
            "message": "Quiz resource not found."
        }), 404

    return error


def success_response(
    message,
    redirect_url=None,
    **data
):

    if wants_json():

        return jsonify({
            "success": True,
            "message": message,
            "redirect_url": redirect_url,
            **data
        })

    flash(message, "success")

    return redirect(

        redirect_url

        or url_for("quizzes.index")

    )


def error_response(
    message,
    status_code=400,
    redirect_url=None
):

    db.session.rollback()

    if wants_json():

        return jsonify({
            "success": False,
            "error": message,
            "message": message
        }), status_code

    flash(message, "error")

    return redirect(

        redirect_url

        or url_for("quizzes.index")

    )


def unexpected_error():

    db.session.rollback()

    current_app.logger.exception(
        "Unexpected quiz management error."
    )

    return error_response(
        "An unexpected error occurred. Please try again.",
        500
    )


def api_error(message, status_code=400):

    db.session.rollback()

    return jsonify({
        "success": False,
        "error": message,
        "message": message
    }), status_code


def api_unexpected_error():

    db.session.rollback()

    current_app.logger.exception(
        "Unexpected quiz API error."
    )

    return api_error(
        "Unable to process your request.",
        500
    )


def get_request_data():

    if request.is_json:

        data = request.get_json(
            silent=True
        )

        if not isinstance(data, dict):

            raise ValueError(
                "Invalid JSON request."
            )

        return data

    return request.form


def positive_integer(value, field_name):

    if isinstance(value, bool):

        raise ValueError(
            f"Invalid {field_name}."
        )

    if not isinstance(value, (int, str)):

        raise ValueError(
            f"Invalid {field_name}."
        )

    try:

        result = int(value)

    except (TypeError, ValueError):

        raise ValueError(
            f"Invalid {field_name}."
        )

    if result <= 0:

        raise ValueError(
            f"Invalid {field_name}."
        )

    return result


# ============================================================
# 1. PERSONAL QUIZ DASHBOARD
# ============================================================

@quizzes_bp.route("/")
def index():

    selected_course = request.args.get(
        "course_id",
        type=int
    )

    selected_topic = request.args.get(
        "topic_id",
        type=int
    )

    selected_status = request.args.get(
        "status",
        default="all",
        type=str
    )

    allowed_statuses = {
        "all",
        "available",
        "saved",
        "in_progress",
        "completed",
        "skipped",
        "archived"
    }

    if selected_status not in allowed_statuses:

        selected_status = "all"

    if selected_course is not None:

        get_owned_or_404(
            Course,
            selected_course
        )

    if selected_topic is not None:

        topic = get_owned_or_404(
            Topic,
            selected_topic
        )

        if (
            selected_course is not None
            and topic.course_id != selected_course
        ):

            raise NotFound()

    courses = owned_query(Course).order_by(
        Course.name.asc()
    ).all()

    topic_query = owned_query(Topic)

    if selected_course is not None:

        topic_query = topic_query.filter_by(
            course_id=selected_course
        )

    topics = topic_query.order_by(
        Topic.title.asc()
    ).all()

    quiz_query = owned_query(Quiz)

    if selected_course is not None:

        quiz_query = quiz_query.filter(

            Quiz.topic.has(
                Topic.course_id == selected_course
            )

        )

    if selected_topic is not None:

        quiz_query = quiz_query.filter(

            Quiz.topic_id == selected_topic

        )

    if selected_status == "all":

        quiz_query = quiz_query.filter(
            Quiz.status != "archived"
        )

    else:

        quiz_query = quiz_query.filter(
            Quiz.status == selected_status
        )

    quizzes = quiz_query.order_by(
        Quiz.created_at.desc(),
        Quiz.id.desc()
    ).all()

    statistics = get_quiz_statistics(
        topic_id=selected_topic
    )

    return render_template(

        "quizzes/index.html",

        courses=courses,

        topics=topics,

        quizzes=quizzes,

        statistics=statistics,

        selected_course=selected_course,

        selected_topic=selected_topic,

        selected_status=selected_status

    )


# ============================================================
# 2. GENERATE PERSONAL AI QUIZ
# ============================================================

@quizzes_bp.route(
    "/generate",
    methods=["POST"]
)
def generate():

    try:

        data = get_request_data()

        topic_id = positive_integer(
            data.get("topic_id"),
            "topic ID"
        )

        get_owned_or_404(
            Topic,
            topic_id
        )

        question_count = positive_integer(
            data.get("question_count", 5),
            "question count"
        )

        if question_count > 20:

            raise ValueError(
                "Maximum question count is 20."
            )

        if request.is_json:

            question_types = data.get(
                "question_types"
            )

        else:

            question_types = request.form.getlist(
                "question_types"
            )

            if not question_types:

                question_types = None

        if question_types is not None:

            if not isinstance(question_types, list):

                raise ValueError(
                    "Invalid question types."
                )

            if not all(
                isinstance(item, str)
                for item in question_types
            ):

                raise ValueError(
                    "Invalid question types."
                )

        quiz = create_quiz_for_topic(

            topic_id=topic_id,

            question_count=question_count,

            question_types=question_types

        )

        message = (

            f"Quiz generated successfully with "
            f"{quiz.total_questions} questions."

        )

        if quiz.total_questions < question_count:

            message = (

                f"Generated {quiz.total_questions} "
                f"questions from the available material."

            )

        return success_response(

            message,

            redirect_url=url_for(
                "quizzes.detail",
                quiz_id=quiz.id
            ),

            quiz_id=quiz.id,

            total_questions=quiz.total_questions

        )

    except ValueError as error:

        return error_response(str(error))

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return unexpected_error()


# ============================================================
# 3. QUIZ DETAILS
# ============================================================

@quizzes_bp.route("/<int:quiz_id>")
def detail(quiz_id):

    try:

        quiz = get_quiz(quiz_id)

        history = get_quiz_history(
            quiz.id
        )

        return render_template(

            "quizzes/detail.html",

            quiz=quiz,

            history=history

        )

    except ValueError as error:

        return error_response(
            str(error),
            404
        )


# ============================================================
# 4. SAVE QUIZ FOR LATER
# ============================================================

@quizzes_bp.route(
    "/<int:quiz_id>/save",
    methods=["POST"]
)
def save(quiz_id):

    try:

        quiz = save_quiz_for_later(
            quiz_id
        )

        return success_response(

            "Quiz saved for later.",

            redirect_url=url_for(
                "quizzes.index"
            ),

            quiz_id=quiz.id,

            status=quiz.status

        )

    except ValueError as error:

        return error_response(str(error))

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return unexpected_error()


# ============================================================
# 5. SKIP OPTIONAL QUIZ
# ============================================================

@quizzes_bp.route(
    "/<int:quiz_id>/skip",
    methods=["POST"]
)
def skip(quiz_id):

    try:

        quiz = skip_quiz(quiz_id)

        return success_response(

            "Quiz skipped. Your study progress "
            "and rewards remain unchanged.",

            redirect_url=url_for(
                "quizzes.index"
            ),

            quiz_id=quiz.id,

            status=quiz.status,

            affects_reward=False

        )

    except ValueError as error:

        return error_response(str(error))

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return unexpected_error()


# ============================================================
# 6. START QUIZ
# ============================================================

@quizzes_bp.route(
    "/<int:quiz_id>/start",
    methods=["POST"]
)
def start(quiz_id):

    try:

        attempt = start_quiz_attempt(
            quiz_id
        )

        return success_response(

            "Quiz started.",

            redirect_url=url_for(
                "quizzes.attempt",
                attempt_id=attempt.id
            ),

            quiz_id=quiz_id,

            attempt_id=attempt.id

        )

    except ValueError as error:

        return error_response(str(error))

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return unexpected_error()


# ============================================================
# 7. RESUME UNFINISHED QUIZ
# ============================================================

@quizzes_bp.route("/<int:quiz_id>/resume")
def resume(quiz_id):

    try:

        active_attempt = resume_quiz_attempt(
            quiz_id
        )

        return redirect(

            url_for(
                "quizzes.attempt",
                attempt_id=active_attempt.id
            )

        )

    except ValueError as error:

        return error_response(str(error))


# ============================================================
# 8. INTERACTIVE QUIZ PAGE
# ============================================================

@quizzes_bp.route("/attempt/<int:attempt_id>")
def attempt(attempt_id):

    try:

        quiz_data = get_attempt_data(
            attempt_id
        )

        return render_template(

            "quizzes/attempt.html",

            quiz_data=quiz_data

        )

    except ValueError as error:

        return error_response(str(error))


# ============================================================
# 9. SAVE INDIVIDUAL ANSWER
# ============================================================

@quizzes_bp.route(
    "/attempt/<int:attempt_id>/answer",
    methods=["POST"]
)
def answer(attempt_id):

    try:

        data = get_request_data()

        question_id = positive_integer(
            data.get("question_id"),
            "question ID"
        )

        owned_attempt = get_owned_or_404(

            QuizAttempt,

            attempt_id

        )

        question = get_owned_or_404(

            QuizQuestion,

            question_id

        )

        if question.quiz_id != owned_attempt.quiz_id:

            raise NotFound()

        if "student_answer" not in data:

            raise ValueError(
                "Student answer is missing."
            )

        student_answer = data.get(
            "student_answer"
        )

        saved_answer = save_student_answer(

            attempt_id=attempt_id,

            question_id=question_id,

            student_answer=student_answer

        )

        current_attempt = saved_answer.attempt

        response = jsonify({

            "success": True,

            "message": "Answer saved.",

            "question_id": question_id,

            "attempt_id": attempt_id,

            "answered_questions": (
                current_attempt.answered_count
            ),

            "unanswered_questions": (
                current_attempt.unanswered_questions
            ),

            "total_questions": (
                current_attempt.total_questions
            ),

            "progress_percentage": (
                current_attempt.progress_percentage
            )

        })

        response.headers["Cache-Control"] = "no-store"

        return response

    except ValueError as error:

        return api_error(str(error))

    except NotFound:

        return api_error(
            "Quiz resource not found.",
            404
        )

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return api_unexpected_error()


# ============================================================
# 10. ABANDON QUIZ ATTEMPT
# ============================================================

@quizzes_bp.route(
    "/attempt/<int:attempt_id>/abandon",
    methods=["POST"]
)
def abandon(attempt_id):

    try:

        abandoned_attempt = abandon_quiz_attempt(
            attempt_id
        )

        return success_response(

            "Attempt closed without affecting "
            "your academic score.",

            redirect_url=url_for(
                "quizzes.index"
            ),

            attempt_id=abandoned_attempt.id

        )

    except ValueError as error:

        return error_response(str(error))

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return unexpected_error()


# ============================================================
# 11. RETAKE QUIZ
# ============================================================

@quizzes_bp.route(
    "/<int:quiz_id>/retake",
    methods=["POST"]
)
def retake(quiz_id):

    try:

        new_attempt = retake_quiz(
            quiz_id
        )

        return success_response(

            "New quiz attempt started.",

            redirect_url=url_for(
                "quizzes.attempt",
                attempt_id=new_attempt.id
            ),

            attempt_id=new_attempt.id,

            attempt_number=new_attempt.attempt_number

        )

    except ValueError as error:

        return error_response(str(error))

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return unexpected_error()


# ============================================================
# 12. QUIZ ATTEMPT HISTORY
# ============================================================

@quizzes_bp.route("/<int:quiz_id>/history")
def history(quiz_id):

    try:

        quiz = get_quiz(quiz_id)

        attempts = get_quiz_history(

            quiz_id=quiz.id,

            include_abandoned=True

        )

        return render_template(

            "quizzes/history.html",

            quiz=quiz,

            attempts=attempts

        )

    except ValueError as error:

        return error_response(str(error))


# ============================================================
# 13. ARCHIVE QUIZ
# ============================================================

@quizzes_bp.route(
    "/<int:quiz_id>/archive",
    methods=["POST"]
)
def archive(quiz_id):

    try:

        quiz = archive_quiz(quiz_id)

        return success_response(

            "Quiz archived successfully.",

            redirect_url=url_for(
                "quizzes.index"
            ),

            quiz_id=quiz.id

        )

    except ValueError as error:

        return error_response(str(error))

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return unexpected_error()


# ============================================================
# 14. RESTORE ARCHIVED QUIZ
# ============================================================

@quizzes_bp.route(
    "/<int:quiz_id>/restore",
    methods=["POST"]
)
def restore(quiz_id):

    try:

        quiz = restore_quiz(quiz_id)

        return success_response(

            "Quiz restored successfully.",

            redirect_url=url_for(
                "quizzes.index"
            ),

            quiz_id=quiz.id

        )

    except ValueError as error:

        return error_response(str(error))

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return unexpected_error()


# ============================================================
# 15. PERSONAL QUIZ STATISTICS API
# ============================================================

@quizzes_bp.route("/api/statistics")
def statistics():

    try:

        topic_id = request.args.get(
            "topic_id"
        )

        if topic_id is not None:

            topic_id = positive_integer(
                topic_id,
                "topic ID"
            )

            get_owned_or_404(
                Topic,
                topic_id
            )

        statistics_data = get_quiz_statistics(
            topic_id=topic_id
        )

        return jsonify({

            "success": True,

            "statistics": statistics_data

        })

    except ValueError as error:

        return api_error(str(error))

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return api_unexpected_error()


# ============================================================
# 16. CHECK QUIZ AVAILABILITY
# ============================================================

@quizzes_bp.route(
    "/api/availability/<int:topic_id>"
)
def availability(topic_id):

    try:

        result = check_quiz_availability(
            topic_id
        )

        return jsonify({

            "success": True,

            **result

        })

    except ValueError as error:

        return api_error(
            str(error),
            404
        )

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return api_unexpected_error()


# ============================================================
# 17. GET SAVED QUIZ PROGRESS
# ============================================================

@quizzes_bp.route(
    "/api/attempt/<int:attempt_id>"
)
def attempt_progress(attempt_id):

    try:

        data = get_attempt_data(
            attempt_id
        )

        response = jsonify({

            "success": True,

            "attempt": data

        })

        response.headers["Cache-Control"] = "no-store"

        return response

    except ValueError as error:

        return api_error(str(error))

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return api_unexpected_error()


# ============================================================
# 18. GET QUIZZES BY TOPIC
# ============================================================

@quizzes_bp.route(
    "/api/topic/<int:topic_id>"
)
def topic_quizzes(topic_id):

    try:

        quizzes = get_topic_quizzes(
            topic_id
        )

        result = []

        for quiz in quizzes:

            result.append({

                "id": quiz.id,

                "title": quiz.title,

                "status": quiz.status,

                "total_questions": quiz.total_questions,

                "difficulty": quiz.difficulty,

                "difficulty_label": quiz.difficulty_label,

                "attempt_count": quiz.attempt_count,

                "best_score": quiz.best_score,

                "latest_score": quiz.latest_score,

                "average_score": quiz.average_score,

                "is_required": False,

                "affects_reward": False,

                "created_at": (
                    quiz.created_at.isoformat()
                    + "Z"
                )

            })

        return jsonify({

            "success": True,

            "topic_id": topic_id,

            "total_quizzes": len(result),

            "quizzes": result

        })

    except ValueError as error:

        return api_error(
            str(error),
            404
        )

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return api_unexpected_error()


# ============================================================
# 19. SUBMIT AND GRADE QUIZ
# ============================================================

@quizzes_bp.route(
    "/attempt/<int:attempt_id>/submit",
    methods=["POST"]
)
def submit(attempt_id):

    attempt = get_owned_or_404(

        QuizAttempt,

        attempt_id

    )

    try:

        results_url = url_for(

            "quizzes.results",

            attempt_id=attempt.id

        )

        completed_attempt = submit_quiz_attempt(
            attempt.id
        )

        if request.is_json:

            return jsonify({

                "success": True,

                "message": "Quiz submitted successfully.",

                "attempt_id": completed_attempt.id,

                "score": completed_attempt.score,

                "passed": completed_attempt.passed,

                "redirect_url": results_url

            })

        flash(

            "Quiz submitted successfully.",

            "success"

        )

        return redirect(results_url)

    except ValueError as error:

        db.session.rollback()

        if request.is_json:

            return jsonify({

                "success": False,

                "message": str(error),

                "error": str(error)

            }), 400

        flash(str(error), "error")

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Quiz submission failed"
        )

        if request.is_json:

            return jsonify({

                "success": False,

                "message": (
                    "Unable to submit quiz. Please try again."
                ),

                "error": (
                    "Unable to submit quiz. Please try again."
                )

            }), 500

        flash(

            "Unable to submit quiz. Please try again.",

            "error"

        )

    return redirect(

        url_for(

            "quizzes.detail",

            quiz_id=attempt.quiz_id

        )

    )


# ============================================================
# 20. VIEW PERSONAL QUIZ RESULTS
# ============================================================

@quizzes_bp.route(
    "/attempt/<int:attempt_id>/results"
)
def results(attempt_id):

    attempt = get_owned_or_404(

        QuizAttempt,

        attempt_id

    )

    if attempt.status != "completed":

        flash(

            "Complete the quiz before viewing its results.",

            "error"

        )

        return redirect(

            url_for(

                "quizzes.detail",

                quiz_id=attempt.quiz_id

            )

        )

    try:

        result_data = get_quiz_results(
            attempt.id
        )

        context = {

            **result_data

        } if isinstance(result_data, dict) else {}

        context.setdefault("attempt", attempt)

        context.setdefault("quiz", attempt.quiz)

        context.setdefault("result", result_data)

        context.setdefault("results", result_data)

        context.setdefault("result_data", result_data)

        return render_template(

            "quizzes/results.html",

            **context

        )

    except ValueError as error:

        return error_response(

            str(error),

            redirect_url=url_for(
                "quizzes.detail",
                quiz_id=attempt.quiz_id
            )

        )

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        return unexpected_error()


# ============================================================
# 21. GENERATE PERSONAL REVISION TASKS
# ============================================================

@quizzes_bp.route(
    "/attempt/<int:attempt_id>/revision",
    methods=["POST"]
)
def revision(attempt_id):

    attempt = get_owned_or_404(

        QuizAttempt,

        attempt_id

    )

    results_url = url_for(

        "quizzes.results",

        attempt_id=attempt.id

    )

    if attempt.status != "completed":

        flash(

            "Complete the quiz before generating revision tasks.",

            "error"

        )

        return redirect(

            url_for(

                "quizzes.detail",

                quiz_id=attempt.quiz_id

            )

        )

    try:

        get_owned_or_404(

            Topic,

            attempt.quiz.topic_id

        )

        result = create_revision_tasks(

            attempt.quiz.topic_id

        )

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "error")

        return redirect(results_url)

    except HTTPException:

        db.session.rollback()
        raise

    except Exception:

        db.session.rollback()

        current_app.logger.exception(

            "Revision task generation failed"

        )

        flash(

            "Unable to generate revision tasks.",

            "error"

        )

        return redirect(results_url)

    if result["created"] == 0:

        if result["skipped"] > 0:

            flash(

                "Recommended revision tasks already exist.",

                "success"

            )

        else:

            flash(

                "No concepts currently meet the revision threshold.",

                "success"

            )

        return redirect(results_url)

    flash(

        f"{result['created']} revision tasks created. "

        f"{result['total_minutes']} additional study minutes.",

        "success"

    )

    # Regenerate only when requested by the student.

    if request.form.get("regenerate_schedule") == "yes":

        try:

            schedule_result = create_study_schedule(

                days=7,

                session_minutes=50,

                break_minutes=10,

                max_daily_minutes=240

            )

            flash(

                f"Study schedule updated. "

                f"{schedule_result['total_sessions']} "

                "sessions generated.",

                "success"

            )

        except ValueError as error:

            db.session.rollback()

            flash(

                "Revision tasks were saved, but the schedule "

                f"could not be generated: {error}",

                "error"

            )

        except HTTPException:

            db.session.rollback()
            raise

        except Exception:

            db.session.rollback()

            current_app.logger.exception(

                "Revision scheduling failed"

            )

            flash(

                "Revision tasks were saved. "

                "Generate your schedule manually.",

                "error"

            )

    return redirect(

        url_for("schedule.index")

    )