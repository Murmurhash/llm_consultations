"""Celery-задачи Bot Service.

Задача ``llm_request`` забирается воркером из RabbitMQ, отправляет
запрос в OpenRouter и доставляет ответ пользователю через Telegram
Bot HTTP API. Внутри воркера живёт собственный event loop, поэтому
для async-кода мы используем ``asyncio.new_event_loop`` + ``run_until_complete``.
"""

import asyncio
import logging

import httpx

from app.core.config import settings
from app.infra.celery_app import celery_app
from app.services.openrouter_client import call_openrouter

logger = logging.getLogger(__name__)

# Прямой URL Telegram Bot API: воркеру не нужен полноценный aiogram-Bot,
# одного POST-а достаточно.
_TELEGRAM_API = "https://api.telegram.org"


@celery_app.task(name="llm_request", bind=True, max_retries=2)
def llm_request(self, tg_chat_id: int, prompt: str) -> str:  # noqa: ANN001
    """Целиком обрабатывает запрос пользователя.

    Шаги:
        1. Спрашиваем LLM через OpenRouter.
        2. Отправляем ответ пользователю в Telegram.
        3. Возвращаем текст ответа в Celery-результат (он уезжает в Redis).

    При исключении задача ретраится максимум 2 раза с задержкой 5 секунд.
    """
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_run(tg_chat_id, prompt))
    except Exception as exc:  # noqa: BLE001
        logger.exception("LLM task failed (chat_id=%s)", tg_chat_id)
        raise self.retry(exc=exc, countdown=5)
    finally:
        loop.close()


async def _run(tg_chat_id: int, prompt: str) -> str:
    """Асинхронная часть задачи: вызвать LLM и отослать ответ в Telegram."""
    answer = await call_openrouter(prompt)
    await _send_to_telegram(tg_chat_id, answer)
    return answer


async def _send_to_telegram(chat_id: int, text: str) -> None:
    """Отправляет текстовое сообщение в Telegram через Bot HTTP API.

    Сообщения, которые длиннее лимита Telegram (4096), режутся по кускам.
    Это не идеальный сплит (можно резать по предложениям), но достаточный
    для учебной постановки.
    """
    url = f"{_TELEGRAM_API}/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    chunk_size = 4000

    async with httpx.AsyncClient(timeout=15.0) as client:
        for i in range(0, len(text), chunk_size):
            chunk = text[i : i + chunk_size]
            await client.post(url, json={"chat_id": chat_id, "text": chunk})
