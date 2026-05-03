"""Базовый декларативный класс SQLAlchemy.

Все ORM-модели проекта наследуются от ``Base``. Сам по себе файл не
содержит никаких моделей, чтобы не возникало циклических импортов.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Корневой класс для всех ORM-моделей Auth Service."""
