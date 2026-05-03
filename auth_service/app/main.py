"""Точка входа FastAPI-приложения Auth Service.

Файл собирает приложение «как композицию»: подключает роутеры,
описывает lifespan для подготовки БД и системные ручки уровня
инфраструктуры (например ``/health``). Здесь намеренно нет
бизнес-логики и прямых обращений к БД.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from app.api.router import api_router
from app.db.base import Base
from app.db.session import engine


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """При старте приложения создаём недостающие таблицы.

    Для прод-системы это место заняли бы Alembic-миграции; в учебном
    проекте достаточно ``Base.metadata.create_all`` — он идемпотентен.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Auth Service",
    description="Регистрация пользователей и выпуск JWT-токенов",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(api_router)


@app.get("/health", tags=["system"], summary="Проверка работоспособности")
async def health() -> dict[str, str]:
    """Простой liveness-эндпоинт для docker-healthcheck."""
    return {"status": "ok"}
