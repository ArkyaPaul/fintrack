from celery import Celery # type: ignore
from celery.schedules import crontab # type: ignore
from app.core.config import settings

celery_app = Celery(
    "fintrack_tasks",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    result_expires=86400,
    # Explicitly register task modules by string so Celery imports them safely
    imports=["app.tasks.export_task","app.tasks.recurring"],
    
    timezone="Asia/Kolkata",
    enable_utc=True,
    beat_schedule={
        "generate-recurring-transactions-daily": {
            "task": "app.tasks.recurring.process_due_transactions",
            "schedule": crontab(hour=10, minute=0),
        },
    },
)

# Tell Celery to autodiscover any tasks inside the app.tasks package
celery_app.autodiscover_tasks(["app.tasks"])
