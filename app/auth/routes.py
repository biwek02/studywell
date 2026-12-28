import hashlib
import secrets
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
from app.auth.models import User, AccountSecurity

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
                security = db.session.get(AccountSecurity, user.id)
                session["account_version"] = security.version if security else 0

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

def security_for(user):
    record = db.session.get(AccountSecurity, user.id)
    if record is None:
        record = AccountSecurity(user_id=user.id, version=0)
        db.session.add(record)
    return record


def new_password(user):
    password = request.form.get("password", "")
    if password != request.form.get("confirm_password"):
        raise ValueError("Passwords do not match.")
    user.set_password(password)


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    code = None
    if request.method == "POST":
        try:
            action = request.form.get("action")
            if action == "name":
                name = request.form.get("display_name", "").strip()
                if not 1 <= len(name) <= 100:
                    raise ValueError("Enter a name of up to 100 characters.")
                current_user.display_name = name
            elif action in ("password", "code"):
                if not current_user.check_password(request.form.get("current_password")):
                    raise ValueError("Check your current password.")
                record = security_for(current_user)
                if action == "password":
                    new_password(current_user)
                    record.version += 1
                    record.recovery_digest = None
                else:
                    code = secrets.token_urlsafe(32)
                    record.recovery_digest = hashlib.sha256(code.encode()).hexdigest()
            else:
                abort(400)
            db.session.commit()
            if action == "password":
                session["account_version"] = record.version
            if not code:
                flash("Changes saved.", "success")
                return redirect(url_for("auth.profile"))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "error")
    security = db.session.get(AccountSecurity, current_user.id)
    return render_template("auth/profile.html", code=code,
                           has_code=bool(security and security.recovery_digest)), 200, {
        "Cache-Control": "no-store"
    }


@auth_bp.route("/recover", methods=["GET", "POST"])
def recover():
    if request.method == "POST":
        digest = hashlib.sha256(request.form.get("code", "").strip().encode()).hexdigest()
        try:
            # Consume the code atomically, including on SQLite.
            record = AccountSecurity.query.filter_by(recovery_digest=digest).first()
            if not record or AccountSecurity.query.filter_by(recovery_digest=digest).update(
                {"recovery_digest": None, "version": AccountSecurity.version + 1}
            ) != 1:
                raise ValueError("Invalid or already used recovery code.")
            new_password(db.session.get(User, record.user_id))
            db.session.commit()
            session.clear()
            flash("Password reset. Sign in and generate a new recovery code.", "success")
            return redirect(url_for("auth.login"))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "error")
    return render_template("auth/recover.html")
