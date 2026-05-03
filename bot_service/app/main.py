"""Минимальный FastAPI-сервис рядом с ботом.

Используется для healthcheck-а в docker-compose и для случая, если
наружу нужно дать какой-нибудь служебный HTTP-эндпоинт. Логика
Telegram-бота и работа с Celery/Redis сюда не попадают.
"""

from fastapi import FastAPI

app = FastAPI(
    title="Bot Service (HTTP shell)",
    version="0.1.0",
)


@app.get("/health", tags=["system"], summary="Проверка работоспособности")
async def health() -> dict[str, str]:
    """Liveness-эндпоинт для docker-healthcheck и мониторинга."""
    return {"status": "ok"}
