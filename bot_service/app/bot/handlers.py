"""Обработчики Telegram-сообщений.

Логика по командам:
* ``/start`` — приветствие и краткий гайд.
* ``/token <JWT>`` — валидируем токен (подпись, срок) и сохраняем в Redis
  под ключом ``token:<tg_user_id>``.
* любой текст — проверяем JWT в Redis и, если он валиден, ставим задачу
  ``llm_request`` в Celery; пользователю отправляем подтверждение.

Никаких прямых вызовов LLM здесь нет — всё уходит в очередь.
"""

import logging

from aiogram import Router, types
from aiogram.filters import Command, CommandStart

from app.core.jwt import decode_and_validate
from app.infra.redis import get_redis
from app.tasks.llm_tasks import llm_request

router = Router()
logger = logging.getLogger(__name__)


# Подсказка пользователю, чтобы он не путался в формате токена.
_HELP_TEXT = (
    "Это бот с доступом к большой языковой модели по JWT-токену.\n"
    "Сначала отправьте токен командой: /token <JWT>\n"
    "Потом просто напишите вопрос — и я постараюсь на него ответить."
)


def _redis_key(tg_user_id: int) -> str:
    """Единая схема ключа: легче искать в Redis при отладке."""
    return f"token:{tg_user_id}"


@router.message(CommandStart())
async def cmd_start(message: types.Message) -> None:
    """Стартовое приветствие."""
    await message.answer(_HELP_TEXT)


@router.message(Command("token"))
async def cmd_token(message: types.Message) -> None:
    """Принимает JWT, валидирует его и сохраняет в Redis."""
    text = message.text or ""
    parts = text.split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("Использование: /token <JWT>")
        return

    token = parts[1].strip()

    try:
        decode_and_validate(token)
    except ValueError:
        await message.answer(
            "Токен невалиден или истёк. "
            "Получите новый в Auth Service и попробуйте снова."
        )
        return

    user_id = message.from_user.id  # type: ignore[union-attr]
    redis = get_redis()
    try:
        await redis.set(_redis_key(user_id), token)
    finally:
        # Закрываем клиента, чтобы не оставлять висящих соединений
        # (особенно актуально, если get_redis() создаёт новый клиент
        # на каждый вызов).
        await redis.aclose()

    await message.answer("Токен сохранён. Теперь можно отправлять запросы модели.")


@router.message()
async def handle_text(message: types.Message) -> None:
    """Любое текстовое сообщение трактуем как запрос к LLM."""
    user_id = message.from_user.id  # type: ignore[union-attr]
    chat_id = message.chat.id

    redis = get_redis()
    try:
        token = await redis.get(_redis_key(user_id))
    finally:
        await redis.aclose()

    if not token:
        await message.answer(
            "Сначала отправьте токен командой /token <JWT>. "
            "Получить токен можно в Auth Service."
        )
        return

    try:
        decode_and_validate(token)
    except ValueError:
        await message.answer(
            "Ваш токен истёк или невалиден. Получите новый в Auth Service "
            "и пришлите его командой /token <JWT>."
        )
        return

    prompt = (message.text or "").strip()
    if not prompt:
        await message.answer("Пустой запрос. Напишите вопрос текстом.")
        return

    # Кладём задачу в RabbitMQ; ответ пользователю отправит воркер.
    llm_request.delay(chat_id, prompt)

    await message.answer("Запрос принят. Ответ придёт следующим сообщением.")
