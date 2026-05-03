"""Pydantic-схемы публичного представления пользователя.

Важно: поля с секретами (например ``password_hash``) сюда не попадают —
схема используется в ответе ``GET /auth/me`` и должна быть безопасна
для публикации.
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, ConfigDict


class UserPublic(BaseModel):
    """Профиль пользователя без чувствительных полей."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: str
    created_at: datetime
