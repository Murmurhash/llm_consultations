"""Сборка aiogram-бота и диспетчера.

Здесь только сборка: создаём ``Bot`` и ``Dispatcher``, подключаем
роутер с обработчиками. Бизнес-логика и работа с Redis/Celery находятся
в ``handlers.py``.
"""

from aiogram import Bot, Dispatcher

from app.bot.handlers import router as handlers_router
from app.core.config import settings

bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
dp = Dispatcher()
dp.include_router(handlers_router)
