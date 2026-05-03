"""Инициализация Celery-приложения.

Брокер задач — RabbitMQ, backend результатов — Redis. Имя приложения
``bot_service`` появляется в логах воркера и в RabbitMQ-management.

Важно: чтобы воркер «увидел» задачу ``llm_request`` и не ругался
на ``KeyError``, мы делаем явный импорт модуля задач в самом низу файла.
``autodiscover_tasks`` тоже включён — для совместимости, если в будущем
появятся ещё пакеты с задачами.
"""

from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "bot_service",
    broker=settings.RABBITMQ_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Таймаут одной задачи: при недоступности OpenRouter не висим вечно.
    task_soft_time_limit=120,
    task_time_limit=180,
)

celery_app.autodiscover_tasks(["app.tasks"])

# Явный импорт гарантирует регистрацию задач при старте воркера.
import app.tasks.llm_tasks  # noqa: E402, F401
