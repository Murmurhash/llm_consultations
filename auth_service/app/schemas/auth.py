"""Pydantic-схемы для входов/выходов эндпоинтов аутентификации."""

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    """Тело запроса на ``POST /auth/register``."""

    email: EmailStr = Field(description="E-mail пользователя в формате RFC 5322")
    password: str = Field(min_length=1, description="Пароль (открытый текст)")


class TokenResponse(BaseModel):
    """Стандартный ответ с JWT для эндпоинтов register/login."""

    access_token: str
    token_type: str = "bearer"
