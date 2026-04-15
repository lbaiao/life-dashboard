from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from app.core.config import get_settings

MIGRATION_LOCK_ID = 4815162342

REQUIRED_TABLES = (
    "users",
    "goals",
    "task_templates",
    "task_instances",
    "reminders",
    "task_events",
    "chat_messages",
    "device_tokens",
    "user_notification_preferences",
)


def run_migrations_to_head() -> None:
    config = Config("/app/alembic.ini")
    database_url = get_settings().database_url

    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            if connection.dialect.name == "postgresql":
                connection.execute(text("SELECT pg_advisory_lock(:lock_id)"), {"lock_id": MIGRATION_LOCK_ID})
            try:
                command.upgrade(config, "head")
            finally:
                if connection.dialect.name == "postgresql":
                    connection.execute(text("SELECT pg_advisory_unlock(:lock_id)"), {"lock_id": MIGRATION_LOCK_ID})
    finally:
        engine.dispose()


def verify_required_tables(database_url: str) -> None:
    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        missing = [table for table in REQUIRED_TABLES if not inspector.has_table(table)]
    finally:
        engine.dispose()

    if missing:
        missing_csv = ", ".join(missing)
        raise RuntimeError(
            "database schema is incomplete after alembic upgrade; "
            f"missing tables: {missing_csv}. "
            "This usually means the database was stamped to the migration revision without actually applying the schema. "
            "Reset the database or downgrade/stamp it correctly, then rerun 'alembic upgrade head'."
        )
