from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "sentinel",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    worker_max_tasks_per_child=50,
    task_acks_late=True,
    broker_connection_retry_on_startup=True,
)
