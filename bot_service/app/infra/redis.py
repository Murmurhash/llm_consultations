"""Точка получения асинхронного Redis-клиента.

Один общий ``get_redis()`` упрощает мокирование в тестах: достаточно
запатчить ``app.bot.handlers.get_redis``, чтобы хэндлеры использовали
``fakeredis`` вместо настоящего Redis.
"""

import redis.asyncio as aioredis

from app.core.config import settings


def get_redis() -> aioredis.Redis:
    """Возвращает async Redis-клиент, сконфигурированный из ``settings.REDIS_URL``.

    Каждый вызов создаёт новый клиент: aiogram-хэндлер открывает соединение
    на время одной операции и закрывает его в ``finally``. Это проще
    жизненного цикла «один клиент на приложение» и не требует пула
    соединений с lifespan-управлением.
    """
    return aioredis.from_url(settings.REDIS_URL, decode_responses=True)
