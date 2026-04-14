from app.db.session import SessionLocal
from app.services.scheduling_service import cleanup_reminders


def run() -> int:
    with SessionLocal() as db:
        return cleanup_reminders(db)


if __name__ == "__main__":
    print(run())
