import os

from pathlib import Path
from dotenv import load_dotenv


load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


class Config:

    # Application environment

    IS_PRODUCTION = (
        os.getenv("APP_ENV", "development")
        .lower() == "production"
    )

    DEBUG = False

    SECRET_KEY = os.getenv("SECRET_KEY")


    # Database configuration

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///study.db"
    )

    # Use the installed psycopg 3 driver for standard Render URLs.
    if SQLALCHEMY_DATABASE_URI.startswith(("postgres://", "postgresql://")):
        SQLALCHEMY_DATABASE_URI = "postgresql+psycopg://" + SQLALCHEMY_DATABASE_URI.split("://", 1)[1]

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Replace idle connections closed by the database before starting a transaction.
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}


    # Student registration

    ENABLE_SELF_REGISTRATION = (
        os.getenv(
            "ENABLE_SELF_REGISTRATION", "false"
        ).lower() == "true"
    )

    OWNERSHIP_READY = (
        os.getenv(
            "OWNERSHIP_READY", "false"
        ).lower() == "true"
    )


    # File uploads

    UPLOAD_FOLDER = os.getenv(
        "UPLOAD_FOLDER",
        str(BASE_DIR / "uploads")
    )

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024


    # Session security

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = IS_PRODUCTION

    REMEMBER_COOKIE_HTTPONLY = True

    REMEMBER_COOKIE_SECURE = IS_PRODUCTION

    REMEMBER_COOKIE_SAMESITE = "Lax"