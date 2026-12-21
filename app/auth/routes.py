import click
import os

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    current_app,
    abort
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from app.extensions import db
from app.auth.models import User

from app.auth.service import (
    create_user,
    authenticate_user,
    record_login
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/auth"
)


# ============================================================
# REGISTRATION AVAILABILITY
# ============================================================

def registration_allowed():

    if (
        current_app.config.get(
            "ENABLE_SELF_REGISTRATION", False
        )
        and current_app.config.get(
            "OWNERSHIP_READY", False
        )
    ):

        return True

    # Allow initial account creation locally.

    return (
        current_app.debug
        and os.environ.get("STUDYAI_OWNER_SETUP") == "1"
        and request.remote_addr in ("127.0.0.1", "::1")
        and User.query.first() is None
    )


# ============================================================
# LOGIN
# ============================================================

@auth_bp.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if current_user.is_authenticated:

        return redirect(
            url_for("dashboard.index")
        )

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        user = authenticate_user(
            username,
            password
        )

        if user is None:

            flash(
                "Invalid username or password.",
                "error"
            )

        else:

            try:

                record_login(user)

                session.clear()

                if not login_user(user, remember=False):

                    raise ValueError(
                        "Account is unavailable."
                    )

                flash(
                    f"Welcome, {user.display_name}!",
                    "success"
                )

                return redirect(
                    url_for("dashboard.index")
                )

            except Exception:

                db.session.rollback()

                current_app.logger.exception(
                    "Login failed"
                )

                flash(
                    "Unable to log in. Please try again.",
                    "error"
                )

    return render_template(
        "auth/index.html",
        mode="login",
        registration_open=registration_allowed()
    )


# ============================================================
# CREATE ACCOUNT
# ============================================================

@auth_bp.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if current_user.is_authenticated:

        return redirect(
            url_for("dashboard.index")
        )

    if not registration_allowed():

        abort(404)

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        display_name = request.form.get(
            "display_name", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        try:

            if password != confirm_password:

                raise ValueError(
                    "Passwords do not match."
                )

            create_user(
                username,
                display_name,
                password
            )

            flash(
                "Account created successfully. "
                "You can now sign in.",
                "success"
            )

            return redirect(
                url_for("auth.login")
            )

        except ValueError as error:

            db.session.rollback()

            flash(str(error), "error")

        except Exception:

            db.session.rollback()

            current_app.logger.exception(
                "Registration failed"
            )

            flash(
                "Unable to create account.",
                "error"
            )

    return render_template(
        "auth/index.html",
        mode="register",
        registration_open=registration_allowed()
    )


# ============================================================
# LOGOUT
# ============================================================

@auth_bp.route(
    "/logout",
    methods=["POST"]
)
@login_required
def logout():

    logout_user()

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(
        url_for("auth.login")
    )


# ============================================================
# TERMINAL ACCOUNT CREATION
# ============================================================

def register_auth_commands(app):

    @app.cli.command("create-owner")
    def create_owner():

        if User.query.first() is not None:

            raise click.ClickException(
                "An account already exists."
            )

        username = click.prompt(
            "Username"
        )

        display_name = click.prompt(
            "Display name"
        )

        password = click.prompt(
            "Password",
            hide_input=True,
            confirmation_prompt=True
        )

        try:

            user = create_user(
                username,
                display_name,
                password
            )

        except ValueError as error:

            db.session.rollback()

            raise click.ClickException(
                str(error)
            )

        click.echo(
            f"Owner account created: {user.username}"
        )