import sqlalchemy as sa

from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.extensions import db
from app.auth.models import User

from app.models import (
    Course,
    Availability,
    Reward
)

from app.rewards.models import RewardPreference


# Tables that require direct user ownership.

OWNERSHIP_MODELS = [
    Course,
    Availability,
    Reward,
    RewardPreference
]


def migrate_ownership():

    from run import app

    with app.app_context():

        if db.engine.dialect.name != "sqlite":

            raise RuntimeError(
                "This migration is intended for SQLite only."
            )

        users = User.query.all()

        if len(users) != 1:

            raise RuntimeError(
                "Migration requires exactly one existing account."
            )

        owner = users[0]

        owner_id = owner.id
        username = owner.username

        if not owner.is_active:

            raise RuntimeError(
                "The owner account is inactive."
            )

        tables = []

        for model in OWNERSHIP_MODELS:

            if "owner_id" not in model.__table__.columns:

                raise RuntimeError(
                    f"{model.__name__} is missing owner_id."
                )

            tables.append(model.__tablename__)

        db.session.remove()

        print("\nExisting account:", username)
        print("Owner ID:", owner_id)
        print("Affected tables:", tables)

        print(
            "\nOnly continue if all existing study data "
            "belongs to this account."
        )

        confirmation = input(
            f"Type MIGRATE {username} to continue: "
        ).strip()

        if confirmation != f"MIGRATE {username}":

            print("Migration cancelled.")
            return

        with db.engine.connect() as connection:

            # SQLite requires foreign-key enforcement to
            # be temporarily disabled during table rebuilding.

            original_fk_setting = connection.exec_driver_sql(
                "PRAGMA foreign_keys"
            ).scalar()

            connection.exec_driver_sql(
                "PRAGMA foreign_keys = OFF"
            )

            connection.commit()

            try:

                # Start an explicit transaction so changes
                # can be rolled back if migration fails.

                connection.exec_driver_sql(
                    "BEGIN IMMEDIATE"
                )

                inspector = sa.inspect(connection)

                before_counts = {}

                # Verify existing tables before changes.

                for table in tables:

                    columns = {
                        column["name"]
                        for column in inspector.get_columns(table)
                    }

                    if "owner_id" in columns:

                        raise RuntimeError(
                            f"{table} already contains owner_id. "
                            "Stop and inspect the database."
                        )

                    checks = inspector.get_check_constraints(
                        table
                    )

                    if any(
                        not check.get("name")
                        for check in checks
                    ):

                        raise RuntimeError(
                            f"{table} contains unnamed CHECK "
                            "constraints requiring manual migration."
                        )

                    triggers = connection.execute(
                        sa.text(
                            "SELECT name FROM sqlite_master "
                            "WHERE type = 'trigger' "
                            "AND tbl_name = :table"
                        ),
                        {"table": table}
                    ).fetchall()

                    if triggers:

                        raise RuntimeError(
                            f"{table} contains existing triggers."
                        )

                # Check database relationships before migration.

                violations = connection.exec_driver_sql(
                    "PRAGMA foreign_key_check"
                ).fetchall()

                if violations:

                    raise RuntimeError(
                        f"Existing foreign key violations: "
                        f"{violations}"
                    )

                # Save row counts for all existing tables.

                for table in inspector.get_table_names():

                    quoted = (
                        connection.dialect.identifier_preparer
                        .quote(table)
                    )

                    before_counts[table] = (
                        connection.exec_driver_sql(
                            f"SELECT COUNT(*) FROM {quoted}"
                        ).scalar()
                    )

                context = MigrationContext.configure(
                    connection
                )

                operations = Operations(context)

                for table in tables:

                    print(f"\nMigrating {table}...")

                    # Add a temporary nullable column.

                    operations.add_column(
                        table,
                        sa.Column(
                            "owner_id",
                            sa.Integer(),
                            nullable=True
                        )
                    )

                    quoted = (
                        connection.dialect.identifier_preparer
                        .quote(table)
                    )

                    # Assign existing data to the owner.

                    connection.execute(
                        sa.text(
                            f"UPDATE {quoted} "
                            "SET owner_id = :owner_id"
                        ),
                        {"owner_id": owner_id}
                    )

                    # Make ownership mandatory and add
                    # the foreign key and database index.

                    with operations.batch_alter_table(
                        table,
                        recreate="always"
                    ) as batch:

                        batch.alter_column(
                            "owner_id",
                            existing_type=sa.Integer(),
                            existing_nullable=True,
                            nullable=False
                        )

                        batch.create_foreign_key(
                            f"fk_{table}_owner_id_users",
                            User.__tablename__,
                            ["owner_id"],
                            ["id"]
                        )

                        batch.create_index(
                            f"ix_{table}_owner_id",
                            ["owner_id"],
                            unique=False
                        )

                    print(f"{table}: SUCCESS")

                # Verify that no records disappeared.

                for table, expected in before_counts.items():

                    quoted = (
                        connection.dialect.identifier_preparer
                        .quote(table)
                    )

                    actual = connection.exec_driver_sql(
                        f"SELECT COUNT(*) FROM {quoted}"
                    ).scalar()

                    if actual != expected:

                        raise RuntimeError(
                            f"Row count mismatch in {table}."
                        )

                # Verify foreign key integrity.

                violations = connection.exec_driver_sql(
                    "PRAGMA foreign_key_check"
                ).fetchall()

                if violations:

                    raise RuntimeError(
                        f"Foreign key violations: {violations}"
                    )

                # Verify SQLite integrity.

                integrity = connection.exec_driver_sql(
                    "PRAGMA integrity_check"
                ).scalar()

                if integrity != "ok":

                    raise RuntimeError(
                        f"Database integrity error: {integrity}"
                    )

                connection.commit()

                print("\nALL OWNERSHIP MIGRATIONS PASSED")

                print(
                    f"Existing data assigned to {username}."
                )

                print(
                    "Database row counts and integrity verified."
                )

            except Exception:

                connection.rollback()

                print("\nMIGRATION FAILED")

                print(
                    "Database transaction rolled back."
                )

                raise

            finally:

                connection.exec_driver_sql(
                    f"PRAGMA foreign_keys = {int(original_fk_setting)}"
                )

                connection.commit()


if __name__ == "__main__":

    migrate_ownership()