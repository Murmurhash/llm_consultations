"""Общие фикстуры pytest для bot_service.

Главная задача файла — изолировать тесты от реального Redis и
RabbitMQ: вместо настоящего Redis используется ``fakeredis``,
а Celery в тестах вообще не вызывается (мокирование делается
точечно в каждом тесте).
"""

from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import fakeredis.aioredis
import pytest
from jose import jwt

from app.core.config import settings


@pytest.fixture
def fake_redis() -> fakeredis.aioredis.FakeRedis:
    """In-memory Redis для каждого теста."""
    return fakeredis.aioredis.FakeRedis(decode_responses=True)


@pytest.fixture
def make_token() -> Any:
    """Фабрика JWT-токенов для тестов.

    Удобна, чтобы быстро получить валидный/просроченный/без-sub токен.
    """

    def _factory(
        sub: str | None = "1",
        role: str = "user",
        expired: bool = False,
    ) -> str:
        now = datetime.now(timezone.utc)
        exp = now - timedelta(hours=1) if expired else now + timedelta(hours=1)
        payload: dict[str, Any] = {"role": role, "iat": now, "exp": exp}
        if sub is not None:
            payload["sub"] = sub
        return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALG)

    return _factory


@pytest.fixture
def fake_message() -> Any:
    """Фабрика мок-объектов ``aiogram.types.Message`` с минимально нужными полями."""

    def _factory(
        text: str,
        user_id: int = 12345,
        chat_id: int = 12345,
    ) -> MagicMock:
        message = MagicMock()
        message.text = text
        message.from_user = MagicMock()
        message.from_user.id = user_id
        message.chat = MagicMock()
        message.chat.id = chat_id
        message.answer = AsyncMock()
        return message

    return _factory
