import tempfile

from pathlib import Path
from unittest.mock import patch

from config import Config
from app import create_app
from app.extensions import db


def main():

    with tempfile.TemporaryDirectory() as directory:

        root = Path(directory)

        test_db = root / "registration_test.db"

        database_uri = (
            "sqlite:///" + test_db.as_posix()
        )

        with patch.object(
            Config,
            "SQLALCHEMY_DATABASE_URI",
            database_uri
        ), patch.object(
            Config,
            "UPLOAD_FOLDER",
            str(root / "uploads")
        ):

            app = create_app()

        # Enable registration only for this demo.

        app.config.update(
            ENABLE_SELF_REGISTRATION=True,
            OWNERSHIP_READY=True
        )

        with app.app_context():

            actual_db = Path(
                db.engine.url.database
            ).resolve()

            if actual_db != test_db.resolve():

                raise RuntimeError(
                    "Unsafe database configuration."
                )

        try:

            print("Temporary registration demo started.")

            app.run(
                host="127.0.0.1",
                port=5001,
                debug=False,
                use_reloader=False
            )

        finally:

            with app.app_context():

                db.session.remove()
                db.engine.dispose()


if __name__ == "__main__":

    main()