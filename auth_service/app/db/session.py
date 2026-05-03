"""Асинхронный engine SQLAlchemy и фабрика сессий.

Файл инициализирует движок и фабрику сессий, но **не открывает**
сессию сам по себе. Открытие и закрытие сессии происходит в зависимости
``get_db`` (см. ``app.api.deps``).
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

# echo=False — не засоряем логи SQL-ом; включается при отладке вручную.
engine = create_async_engine(settings.database_url, echo=False)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
