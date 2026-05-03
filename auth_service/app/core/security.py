"""Криптографические примитивы Auth Service.

Здесь собраны все операции, связанные с паролями и токенами:
* хеширование пароля через bcrypt (passlib);
* проверка пароля по сохранённому хешу;
* выпуск JWT access-токена с полями ``sub``, ``role``, ``iat``, ``exp``;
* декодирование JWT с проверкой подписи и срока действия.

Бизнес-логика (usecases) и слой зависимостей (deps) не знают деталей
реализации — они вызывают только эти функции.
"""

from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# Контекст passlib настроен на bcrypt; при необходимости можно добавить
# схемы для постепенной миграции (deprecated="auto").
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Возвращает bcrypt-хеш для переданного пароля."""
    return _pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Проверяет, что ``plain_password`` соответствует сохранённому хешу."""
    return _pwd_context.verify(plain_password, password_hash)


def create_access_token(sub: str, role: str) -> str:
    """Формирует подписанный JWT access-токен.

    Параметры:
        sub: идентификатор пользователя (строка, чтобы соответствовать спеке JWT).
        role: роль пользователя (например, ``user`` или ``admin``).

    Возвращает:
        Закодированный JWT-токен.
    """
    issued_at = datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {
        "sub": sub,
        "role": role,
        "iat": issued_at,
        "exp": expires_at,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALG)


def decode_token(token: str) -> dict:
    """Декодирует JWT и возвращает payload.

    Подпись и срок действия проверяются библиотекой ``python-jose``.
    Любая ошибка валидации поднимается как ``ValueError`` — слой ``deps``
    переводит её в HTTP-исключение.
    """
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALG],
        )
    except JWTError as exc:
        raise ValueError(str(exc)) from exc
