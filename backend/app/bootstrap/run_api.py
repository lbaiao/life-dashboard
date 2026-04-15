import os

from app.core.config import get_settings
from app.workers.bootstrap import run_migrations_to_head, verify_required_tables


def main() -> None:
    settings = get_settings()
    run_migrations_to_head()
    verify_required_tables(settings.database_url)
    os.execvp(
        "uvicorn",
        [
            "uvicorn",
            "app.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
            "--reload",
        ],
    )


if __name__ == "__main__":
    main()
