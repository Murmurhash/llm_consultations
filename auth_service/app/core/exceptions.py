"""Доменные HTTP-исключения Auth Service.

Базовый класс ``BaseHTTPException`` наследуется от ``fastapi.HTTPException``
и хранит ``status_code``/``detail`` на уровне класса. Конкретные исключения
наследуются от него и фиксируют соответствующий код ответа и сообщение.

Все usecase-ы и зависимости должны бросать эти исключения вместо того,
чтобы вручную создавать ``HTTPException``: это упрощает чтение кода и
гарантирует единообразие ответов API.
"""

from fastapi import HTTPException


class BaseHTTPException(HTTPException):
    """Базовое исключение, общее для всех ошибок Auth Service."""

    status_code: int = 500
    detail: str = "Internal server error"

    def __init__(self) -> None:
        super().__init__(status_code=self.status_code, detail=self.detail)


class UserAlreadyExistsError(BaseHTTPException):
    """409 Conflict — пользователь с таким email уже зарегистрирован."""

    status_code = 409
    detail = "User with this email already exists"


class InvalidCredentialsError(BaseHTTPException):
    """401 Unauthorized — неверная пара email/пароль."""

    status_code = 401
    detail = "Invalid email or password"


class InvalidTokenError(BaseHTTPException):
    """401 Unauthorized — токен невалидный (битый, неправильная подпись, нет sub)."""

    status_code = 401
    detail = "Invalid token"


class TokenExpiredError(BaseHTTPException):
    """401 Unauthorized — у токена истёк срок действия."""

    status_code = 401
    detail = "Token has expired"


class UserNotFoundError(BaseHTTPException):
    """404 Not Found — пользователь не найден в БД."""

    status_code = 404
    detail = "User not found"


class PermissionDeniedError(BaseHTTPException):
    """403 Forbidden — действие запрещено для текущей роли."""

    status_code = 403
    detail = "Permission denied"
