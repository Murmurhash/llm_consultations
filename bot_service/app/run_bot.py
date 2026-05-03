"""Точка входа Telegram-бота.

Запускается отдельным процессом в docker-compose. Не использует FastAPI:
aiogram сам поддерживает long-polling Telegram-серверов.
"""

import asyncio
import logging

from app.bot.dispatcher import bot, dp


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s | %(message)s",
    )
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
