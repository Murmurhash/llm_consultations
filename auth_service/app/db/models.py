"""ORM-модели Auth Service."""

from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class User(Base):
    """Учётная запись пользователя.

    Атрибуты:
        id: суррогатный ключ.
        email: уникальный e-mail (уникальный индекс на уровне БД).
        password_hash: bcrypt-хеш пароля. Открытый пароль не хранится никогда.
        role: роль пользователя; по умолчанию ``user``.
        created_at: момент создания записи (timestamp с tz).
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(
        String(320), unique=True, index=True, nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="user")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
