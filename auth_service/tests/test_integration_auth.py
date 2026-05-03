"""Интеграционные тесты эндпоинтов Auth Service.

Поднимаем FastAPI-приложение целиком, подменяем зависимость ``get_db``
на in-memory SQLite и общаемся через ``httpx.AsyncClient`` поверх
``ASGITransport`` — без реальной сети и без отдельного процесса uvicorn.
"""

from typing import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.deps import get_db
from app.db.base import Base
from app.main import app

# E-mail, который используется во всех сценариях ниже. По заданию
# email должен иметь вид <фамилия>@email.com — здесь используется
# реальный e-mail автора работы.
USER_EMAIL = "dina.sdrv@gmail.com"
USER_PASSWORD = "very-secret-pw"

# In-memory SQLite: ":memory:" + shared_cache не нужен, потому что
# движок один и SQLAlchemy переиспользует одно соединение.
TEST_DATABASE_URL = "sqlite+aiosqlite://"

_test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
_TestSessionLocal = async_sessionmaker(
    _test_engine, class_=AsyncSession, expire_on_commit=False
)


async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with _TestSessionLocal() as session:
        yield session


# Подменяем зависимость один раз на уровне модуля.
app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture(autouse=True)
async def _prepare_schema() -> AsyncGenerator[None, None]:
    """Перед каждым тестом создаём схему, после — сносим, чтобы тесты не
    зависели друг от друга."""
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


class TestRegister:
    """``POST /auth/register``."""

    async def test_register_returns_token(self, client: AsyncClient) -> None:
        resp = await client.post(
            "/auth/register",
            json={"email": USER_EMAIL, "password": USER_PASSWORD},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["token_type"] == "bearer"
        assert isinstance(body["access_token"], str) and body["access_token"]

    async def test_duplicate_email_returns_409(self, client: AsyncClient) -> None:
        await client.post(
            "/auth/register",
            json={"email": USER_EMAIL, "password": USER_PASSWORD},
        )
        resp = await client.post(
            "/auth/register",
            json={"email": USER_EMAIL, "password": "another-password"},
        )
        assert resp.status_code == 409


class TestLogin:
    """``POST /auth/login`` (OAuth2 password flow, form-data)."""

    async def test_login_success(self, client: AsyncClient) -> None:
        await client.post(
            "/auth/register",
            json={"email": USER_EMAIL, "password": USER_PASSWORD},
        )
        resp = await client.post(
            "/auth/login",
            data={"username": USER_EMAIL, "password": USER_PASSWORD},
        )
        assert resp.status_code == 200
        assert resp.json()["access_token"]

    async def test_login_with_wrong_password_returns_401(
        self, client: AsyncClient
    ) -> None:
        await client.post(
            "/auth/register",
            json={"email": USER_EMAIL, "password": USER_PASSWORD},
        )
        resp = await client.post(
            "/auth/login",
            data={"username": USER_EMAIL, "password": "totally-wrong"},
        )
        assert resp.status_code == 401

    async def test_login_with_unknown_user_returns_401(
        self, client: AsyncClient
    ) -> None:
        resp = await client.post(
            "/auth/login",
            data={"username": "ghost@email.com", "password": USER_PASSWORD},
        )
        assert resp.status_code == 401


class TestMe:
    """``GET /auth/me``."""

    async def test_me_returns_profile_for_valid_token(
        self, client: AsyncClient
    ) -> None:
        reg = await client.post(
            "/auth/register",
            json={"email": USER_EMAIL, "password": USER_PASSWORD},
        )
        token = reg.json()["access_token"]

        resp = await client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["email"] == USER_EMAIL
        assert body["role"] == "user"
        assert "id" in body and "created_at" in body
        # password_hash никогда не должен попадать в ответ
        assert "password_hash" not in body

    async def test_me_without_token_returns_401(self, client: AsyncClient) -> None:
        resp = await client.get("/auth/me")
        assert resp.status_code == 401

    async def test_me_with_garbage_token_returns_401(
        self, client: AsyncClient
    ) -> None:
        resp = await client.get(
            "/auth/me",
            headers={"Authorization": "Bearer this.is.not.valid"},
        )
        assert resp.status_code == 401


class TestFullFlow:
    """End-to-end: register → login → me в одном тесте."""

    async def test_register_login_me(self, client: AsyncClient) -> None:
        reg = await client.post(
            "/auth/register",
            json={"email": USER_EMAIL, "password": USER_PASSWORD},
        )
        assert reg.status_code == 201

        login = await client.post(
            "/auth/login",
            data={"username": USER_EMAIL, "password": USER_PASSWORD},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]

        me = await client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me.status_code == 200
        assert me.json()["email"] == USER_EMAIL
