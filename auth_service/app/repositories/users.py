"""Репозиторий пользователей.

Слой ``repositories`` инкапсулирует все обращения к БД и не содержит
бизнес-логики. Он не знает про HTTP, не выбрасывает HTTPException и
не работает с пайдентик-схемами — только с ORM-моделями.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User


class UsersRepository:
    """CRUD-операции над таблицей ``users``."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: int) -> User | None:
        """Возвращает пользователя по первичному ключу или ``None``."""
        return await self._session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        """Возвращает пользователя по e-mail или ``None``."""
        stmt = select(User).where(User.email == email)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        email: str,
        password_hash: str,
        role: str = "user",
    ) -> User:
        """Создаёт нового пользователя и коммитит транзакцию."""
        user = User(email=email, password_hash=password_hash, role=role)
        self._session.add(user)
        await self._session.commit()
        await self._session.refresh(user)
        return user
