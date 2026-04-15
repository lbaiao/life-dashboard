from rq import cron

from app.workers.jobs import run_daily_planner_job, run_reminder_cleanup_job, run_reminder_dispatcher_job

# Runs hourly so each user's local day is picked up without a per-timezone scheduler process.
cron.register(run_daily_planner_job, queue_name="default", interval=3600)

# Dispatcher runs every minute for due reminders.
cron.register(run_reminder_dispatcher_job, queue_name="default", interval=60)

# Cleanup runs every 15 minutes.
cron.register(run_reminder_cleanup_job, queue_name="default", interval=900)
