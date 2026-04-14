from app.db.session import SessionLocal
from app.models.models import User
from app.services.scheduling_service import generate_tasks_for_user


def run() -> int:
    created = 0
    with SessionLocal() as db:
        for user in db.query(User).all():
            created += len(generate_tasks_for_user(db, user))
    return created


if __name__ == "__main__":
    print(run())
