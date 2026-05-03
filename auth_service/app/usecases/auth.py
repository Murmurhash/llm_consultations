"""Бизнес-логика аутентификации.

Этот слой связывает между собой репозиторий и криптографические функции:
он не знает про FastAPI и не пишет SQL напрямую. Все ошибки бросаются
в виде доменных HTTPException из ``app.core.exceptions``.
"""

from app.core.exceptions import (
    InvalidCredentialsError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.users import UsersRepository
from app.schemas.auth import TokenResponse
from app.schemas.user import UserPublic


class AuthUseCase:
    """Use-case-оркестратор: register / login / me."""

    def __init__(self, users_repo: UsersRepository) -> None:
        self._users_repo = users_repo

    async def register(self, email: str, password: str) -> TokenResponse:
        """Создаёт пользователя и сразу выдаёт ему JWT.

        Если e-mail уже занят — бросаем ``UserAlreadyExistsError`` (409).
        """
        if await self._users_repo.get_by_email(email):
            raise UserAlreadyExistsError()

        user = await self._users_repo.create(
            email=email,
            password_hash=hash_password(password),
        )
        token = create_access_token(sub=str(user.id), role=user.role)
        return TokenResponse(access_token=token)

    async def login(self, email: str, password: str) -> TokenResponse:
        """Аутентифицирует пользователя по паре email/пароль.

        Любая ошибка (нет такого e-mail или пароль не подошёл) превращается
        в одну и ту же ``InvalidCredentialsError`` (401), чтобы по ответу
        сервиса нельзя было перебирать существующие e-mail-ы.
        """
        user = await self._users_repo.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsError()

        token = create_access_token(sub=str(user.id), role=user.role)
        return TokenResponse(access_token=token)

    async def me(self, user_id: int) -> UserPublic:
        """Возвращает публичный профиль пользователя по идентификатору."""
        user = await self._users_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        return UserPublic.model_validate(user)
