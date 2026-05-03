"""Конфигурация Bot Service.

Все параметры читаются из переменных окружения (или ``.env``) и собираются
в один объект ``settings``. Здесь сосредоточены настройки трёх внешних
систем — Telegram, Redis/RabbitMQ и OpenRouter — а также общий с Auth
Service параметр ``JWT_SECRET``.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Параметры запуска Bot Service."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Общие
    APP_NAME: str = "bot-service"
    ENV: str = "local"

    # Telegram
    TELEGRAM_BOT_TOKEN: str = ""

    # JWT — должен совпадать с auth_service.JWT_SECRET
    JWT_SECRET: str = "change_me_super_secret"
    JWT_ALG: str = "HS256"

    # Инфраструктура. Дефолты — для docker-compose.
    REDIS_URL: str = "redis://redis:6379/0"
    RABBITMQ_URL: str = "amqp://guest:guest@rabbitmq:5672//"

    # OpenRouter
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL: str = "stepfun/step-3.5-flash:free"
    OPENROUTER_SITE_URL: str = "https://example.com"
    OPENROUTER_APP_NAME: str = "bot-service"


settings = Settings()
