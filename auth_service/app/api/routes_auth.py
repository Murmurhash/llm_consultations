"""HTTP-эндпоинты раздела ``/auth``.

Маршруты намеренно «тонкие»: они валидируют входные данные, делегируют
работу usecase-у и возвращают результат. SQL и работа с криптографией
здесь не появляется.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import get_auth_uc, get_current_user_id
from app.schemas.auth import RegisterRequest, TokenResponse
from app.schemas.user import UserPublic
from app.usecases.auth import AuthUseCase

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=201,
    summary="Регистрация пользователя",
)
async def register(
    body: RegisterRequest,
    uc: Annotated[AuthUseCase, Depends(get_auth_uc)],
) -> TokenResponse:
    """Создаёт нового пользователя и сразу возвращает JWT."""
    return await uc.register(email=body.email, password=body.password)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Вход (OAuth2 password flow)",
)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    uc: Annotated[AuthUseCase, Depends(get_auth_uc)],
) -> TokenResponse:
    """Аутентифицирует пользователя и выдаёт JWT.

    Принимает данные в формате ``application/x-www-form-urlencoded``:
    поле ``username`` соответствует e-mail.
    """
    return await uc.login(email=form.username, password=form.password)


@router.get(
    "/me",
    response_model=UserPublic,
    summary="Профиль текущего пользователя",
)
async def me(
    user_id: Annotated[int, Depends(get_current_user_id)],
    uc: Annotated[AuthUseCase, Depends(get_auth_uc)],
) -> UserPublic:
    """Возвращает данные пользователя, идентифицированного JWT."""
    return await uc.me(user_id)
