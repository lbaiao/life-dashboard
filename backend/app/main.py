from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, chat, goals, notifications, task_templates, tasks
from app.core.config import get_settings
from app.db.session import Base, engine
from app.services.seed_service import seed_demo_data

settings = get_settings()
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
    Base.metadata.create_all(bind=engine)
    from app.db.session import SessionLocal

    with SessionLocal() as db:
        seed_demo_data(db)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(goals.router)
app.include_router(task_templates.router)
app.include_router(tasks.router)
app.include_router(chat.router)
app.include_router(notifications.router)
