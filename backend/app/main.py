import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError, ProgrammingError

from app.api.routes import auth, chat, goals, notifications, task_templates, tasks
from app.core.config import get_settings
from app.services.seed_service import seed_demo_data
from app.workers.bootstrap import verify_required_tables

settings = get_settings()
logger = logging.getLogger(__name__)
app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    from app.db.session import SessionLocal

    with SessionLocal() as db:
        try:
            seed_demo_data(db)
        except (OperationalError, ProgrammingError):
            logger.warning("database_not_migrated_yet_skip_seed", exc_info=True)


@app.get("/health")
def health() -> dict:
    try:
        verify_required_tables(settings.database_url)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(goals.router)
app.include_router(task_templates.router)
app.include_router(tasks.router)
app.include_router(chat.router)
app.include_router(notifications.router)
