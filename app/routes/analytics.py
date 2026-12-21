from flask import (
    Blueprint,
    render_template,
    jsonify
)

from flask_login import login_required

from app.services.analytics_service import (
    get_academic_analytics
)


analytics_bp = Blueprint(

    "analytics",

    __name__,

    url_prefix="/analytics"

)


# ============================================================
# PERSONAL PERFORMANCE ANALYTICS DASHBOARD
# ============================================================

@analytics_bp.route("/")
@login_required
def index():

    statistics = get_academic_analytics()

    return render_template(

        "analytics/index.html",

        statistics=statistics

    )


# ============================================================
# PERSONAL ANALYTICS API
# ============================================================

@analytics_bp.route("/api")
@login_required
def api():

    response = jsonify(
        get_academic_analytics()
    )

    response.headers["Cache-Control"] = (
        "private, no-store"
    )

    return response