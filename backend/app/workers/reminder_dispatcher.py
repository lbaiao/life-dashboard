from app.db.session import SessionLocal
from app.services.notification_service import dispatch_due_reminders


def run() -> int:
    with SessionLocal() as db:
        return dispatch_due_reminders(db)


if __name__ == "__main__":
    print(run())
