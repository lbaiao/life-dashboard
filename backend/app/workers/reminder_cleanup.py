from app.workers.jobs import run_reminder_cleanup_job as run


if __name__ == "__main__":
    print(run())
