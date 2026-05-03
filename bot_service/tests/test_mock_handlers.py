"""Мок-тесты Telegram-обработчиков.

Reдис подменяется на ``fakeredis``, Celery — на ``unittest.mock.MagicMock``.
Real Redis / RabbitMQ для этих тестов не нужны.

Важно: ``get_redis`` патчим **в модуле ``app.bot.handlers``** — это
именно то место, откуда обработчики берут клиента.
"""

from unittest.mock import MagicMock, patch

import pytest


class TestStartCommand:
    async def test_start_responds_with_help(self, fake_message) -> None:
        from app.bot.handlers import cmd_start

        message = fake_message("/start")
        await cmd_start(message)

        message.answer.assert_called_once()
        text = message.answer.call_args[0][0]
        assert "/token" in text
        assert "JWT" in text


class TestTokenCommand:
    @pytest.fixture(autouse=True)
    def _patch_redis(self, fake_redis):
        self._redis = fake_redis
        with patch("app.bot.handlers.get_redis", return_value=fake_redis):
            yield

    async def test_valid_token_is_saved(self, fake_message, make_token) -> None:
        from app.bot.handlers import cmd_token

        token = make_token(sub="42")
        message = fake_message(f"/token {token}", user_id=999)

        await cmd_token(message)

        stored = await self._redis.get("token:999")
        assert stored == token

        message.answer.assert_called_once()
        assert "сохранён" in message.answer.call_args[0][0].lower()

    async def test_invalid_token_is_rejected(self, fake_message) -> None:
        from app.bot.handlers import cmd_token

        message = fake_message("/token totally-broken-token", user_id=42)

        await cmd_token(message)

        # Ничего не положили в Redis
        assert await self._redis.get("token:42") is None

        message.answer.assert_called_once()
        assert "невалид" in message.answer.call_args[0][0].lower()

    async def test_token_without_argument_shows_usage(self, fake_message) -> None:
        from app.bot.handlers import cmd_token

        message = fake_message("/token")
        await cmd_token(message)

        message.answer.assert_called_once()
        assert "использование" in message.answer.call_args[0][0].lower()


class TestHandleText:
    @pytest.fixture(autouse=True)
    def _patch_redis(self, fake_redis):
        self._redis = fake_redis
        with patch("app.bot.handlers.get_redis", return_value=fake_redis):
            yield

    async def test_message_without_token_is_rejected(self, fake_message) -> None:
        from app.bot.handlers import handle_text

        message = fake_message("Привет!", user_id=1)

        with patch("app.bot.handlers.llm_request") as mock_task:
            await handle_text(message)
            mock_task.delay.assert_not_called()

        message.answer.assert_called_once()
        assert "/token" in message.answer.call_args[0][0]

    async def test_valid_token_enqueues_celery_task(
        self, fake_message, make_token
    ) -> None:
        from app.bot.handlers import handle_text

        token = make_token(sub="7")
        await self._redis.set("token:7", token)

        message = fake_message("Расскажи про Python", user_id=7, chat_id=777)

        with patch("app.bot.handlers.llm_request") as mock_task:
            mock_task.delay = MagicMock()
            await handle_text(message)

            mock_task.delay.assert_called_once_with(777, "Расскажи про Python")

        message.answer.assert_called_once()
        assert "принят" in message.answer.call_args[0][0].lower()

    async def test_expired_token_is_rejected(self, fake_message, make_token) -> None:
        from app.bot.handlers import handle_text

        expired = make_token(sub="3", expired=True)
        await self._redis.set("token:3", expired)

        message = fake_message("Любой текст", user_id=3)

        with patch("app.bot.handlers.llm_request") as mock_task:
            await handle_text(message)
            mock_task.delay.assert_not_called()

        message.answer.assert_called_once()
        text = message.answer.call_args[0][0].lower()
        assert "истёк" in text or "невалид" in text

    async def test_empty_text_is_rejected(self, fake_message, make_token) -> None:
        from app.bot.handlers import handle_text

        token = make_token(sub="9")
        await self._redis.set("token:9", token)

        message = fake_message("   ", user_id=9)

        with patch("app.bot.handlers.llm_request") as mock_task:
            await handle_text(message)
            mock_task.delay.assert_not_called()

        message.answer.assert_called_once()
        assert "пустой" in message.answer.call_args[0][0].lower()
