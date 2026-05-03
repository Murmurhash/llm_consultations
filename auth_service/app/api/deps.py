"""Зависимости (Depends) для API Auth Service.

Здесь живут фабрики, которые FastAPI вызывает для каждой ручки:
* ``get_db`` — выдаёт ``AsyncSession``;
* ``get_users_repo`` — собирает репозиторий поверх сессии;
* ``get_auth_uc`` — собирает usecase поверх репозитория;
* ``get_current_user_id`` — извлекает идентификатор пользователя из JWT
  в заголовке ``Authorization``.
"""

from typing import Annotated, AsyncGenerator

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InvalidTokenError, TokenExpiredError
from app.core.security import decode_token
from app.db.session import AsyncSessionLocal
from app.repositories.users import UsersRepository
from app.usecases.auth import AuthUseCase

# OAuth2-схема нужна, чтобы Swagger UI рисовал кнопку "Authorize"
# и автоматически подставлял заголовок Authorization: Bearer <token>.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Открывает сессию БД на время одного запроса."""
    async with AsyncSessionLocal() as session:
        yield session


async def get_users_repo(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> UsersRepository:
    """Собирает репозиторий пользователей поверх текущей сессии."""
    return UsersRepository(session)


async def get_auth_uc(
    repo: Annotated[UsersRepository, Depends(get_users_repo)],
) -> AuthUseCase:
    """Собирает usecase аутентификации поверх репозитория."""
    return AuthUseCase(repo)


async def get_current_user_id(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> int:
    """Извлекает ``user_id`` из валидного JWT.

    Любая проблема с токеном — отсутствие, неправильная подпись, истёкший
    срок, отсутствие/некорректное ``sub`` — превращается в HTTP 401.
    """
    try:
        payload = decode_token(token)
    except ValueError as exc:
        # python-jose помечает истечение токена строкой "expired" в сообщении.
        if "expired" in str(exc).lower():
            raise TokenExpiredError() from exc
        raise InvalidTokenError() from exc

    sub = payload.get("sub")
    if sub is None:
        raise InvalidTokenError()

    try:
        return int(sub)
    except (TypeError, ValueError) as exc:
        raise InvalidTokenError() from exc
