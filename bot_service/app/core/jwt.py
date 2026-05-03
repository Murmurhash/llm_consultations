"""Валидация JWT в Bot Service.

В Bot Service токены **не выпускаются** и **не модифицируются** — мы
только проверяем подпись и срок действия токена, выпущенного Auth Service.
Любая ошибка валидации поднимается как ``ValueError`` и обрабатывается
вызывающей стороной (Telegram-хэндлером).
"""

from jose import JWTError, jwt

from app.core.config import settings


def decode_and_validate(token: str) -> dict:
    """Декодирует JWT и проверяет, что в нём есть обязательное поле ``sub``.

    Возвращает payload в случае успеха; в противном случае поднимает
    ``ValueError`` с понятным сообщением.
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALG],
        )
    except JWTError as exc:
        # Это включает и истёкший exp, и битую подпись, и битый формат.
        raise ValueError(f"Invalid token: {exc}") from exc

    if "sub" not in payload:
        raise ValueError("Token does not contain required 'sub' claim")

    return payload
