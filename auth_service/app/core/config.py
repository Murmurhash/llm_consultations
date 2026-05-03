"""Конфигурация Auth Service.

Все параметры приложения читаются из переменных окружения (или из файла .env)
через pydantic-settings и собираются в один объект ``settings``, который
импортируется во всех модулях, где нужны настройки.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Контейнер настроек приложения.

    Содержит общие параметры (имя, окружение), параметры выпуска JWT
    и параметры подключения к БД.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Общие
    APP_NAME: str = "auth-service"
    ENV: str = "local"

    # JWT
    JWT_SECRET: str = "change_me_super_secret"
    JWT_ALG: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # БД (SQLite + aiosqlite)
    SQLITE_PATH: str = "./auth.db"

    @property
    def database_url(self) -> str:
        """Строка подключения SQLAlchemy для асинхронного драйвера aiosqlite."""
        return f"sqlite+aiosqlite:///{self.SQLITE_PATH}"


settings = Settings()
