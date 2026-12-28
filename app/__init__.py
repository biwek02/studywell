from pathlib import Path

from flask import (
    Flask,
    request,
    redirect,
    url_for,
    jsonify,
    session
)

from flask_login import current_user

from config import Config

from app.extensions import (
    db,
    csrf,
    login_manager
)


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    if not app.config.get("SECRET_KEY"):

        raise RuntimeError(

            "SECRET_KEY is missing from the .env file."

        )


    # Create required directories.

    Path(app.instance_path).mkdir(

        parents=True,

        exist_ok=True

    )

    Path(app.config["UPLOAD_FOLDER"]).mkdir(

        parents=True,

        exist_ok=True

    )


    # Initialize extensions.

    db.init_app(app)

    csrf.init_app(app)

    login_manager.init_app(app)

    login_manager.login_view = "auth.login"

    login_manager.login_message = (

        "Please log in to continue."

    )


    # Import database models.

    from app import models

    from app.auth.models import User

    from app.rewards.models import RewardPreference


    # Session user loader.

    @login_manager.user_loader
    def load_user(user_id):

        try:

            user = db.session.get(

                User,

                int(user_id)

            )

        except (TypeError, ValueError, OverflowError):

            return None

        if user is None or not user.is_active:

            return None

        from app.auth.models import AccountSecurity
        security = db.session.get(AccountSecurity, user.id)
        if security and security.version != session.get("account_version", 0):
            return None

        return user


    # Import application blueprints.

    from app.routes.dashboard import dashboard_bp

    from app.routes.courses import courses_bp

    from app.routes.syllabus import syllabus_bp

    from app.routes.tasks import tasks_bp

    from app.routes.availability import availability_bp

    from app.routes.schedule import schedule_bp

    from app.routes.sessions import sessions_bp

    from app.routes.topics import topics_bp

    from app.routes.materials import materials_bp

    from app.routes.quizzes import quizzes_bp

    from app.rewards.routes import rewards_bp

    from app.routes.analytics import analytics_bp

    from app.auth.routes import (

        auth_bp,

        register_auth_commands

    )


    # Register application blueprints.

    app.register_blueprint(dashboard_bp)

    app.register_blueprint(courses_bp)

    app.register_blueprint(syllabus_bp)

    app.register_blueprint(tasks_bp)

    app.register_blueprint(availability_bp)

    app.register_blueprint(schedule_bp)

    app.register_blueprint(sessions_bp)

    app.register_blueprint(topics_bp)

    app.register_blueprint(materials_bp)

    app.register_blueprint(quizzes_bp)

    app.register_blueprint(rewards_bp)

    app.register_blueprint(analytics_bp)

    app.register_blueprint(auth_bp)


    # Register owner account CLI command.

    register_auth_commands(app)


    # Protect application routes.

    @app.before_request
    def require_authentication():

        public_endpoints = {

            "auth.login",

            "auth.register",
            "auth.recover",

            "static",

            "dashboard.health"

        }

        if request.endpoint is None:

            return None

        if request.endpoint in public_endpoints:

            return None

        if not current_user.is_authenticated:

            if request.is_json:

                return jsonify({

                    "success": False,

                    "error": "Authentication required."

                }), 401

            return redirect(

                url_for("auth.login")

            )

        return None


    # Create missing database tables.

    with app.app_context():

        db.create_all()


    return app