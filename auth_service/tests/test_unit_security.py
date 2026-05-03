"""Модульные тесты для криптографических примитивов.

Тесты не поднимают FastAPI и не ходят в БД — это «чистые» юнит-тесты.
"""

import time

import pytest

from app.core.security import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    """Хеширование пароля и его проверка через bcrypt."""

    def test_hash_differs_from_plain_password(self) -> None:
        plain = "qwerty-123"
        digest = hash_password(plain)
        assert digest != plain
        # bcrypt-хеши всегда начинаются с $2 (2a/2b/2y)
        assert digest.startswith("$2")

    def test_two_hashes_of_same_password_differ(self) -> None:
        # bcrypt подмешивает соль, поэтому два хеша одинакового пароля
        # обязаны отличаться
        assert hash_password("same-password") != hash_password("same-password")

    def test_verify_returns_true_for_correct_password(self) -> None:
        digest = hash_password("correct-horse-battery-staple")
        assert verify_password("correct-horse-battery-staple", digest) is True

    def test_verify_returns_false_for_wrong_password(self) -> None:
        digest = hash_password("real-password")
        assert verify_password("not-the-real-password", digest) is False


class TestJWT:
    """Выпуск и проверка JWT-токенов."""

    def test_token_is_string_with_three_parts(self) -> None:
        token = create_access_token(sub="1", role="user")
        assert isinstance(token, str)
        # Стандартный JWT — три base64url-части, разделённые точками
        assert token.count(".") == 2

    def test_payload_contains_required_fields(self) -> None:
        token = create_access_token(sub="42", role="user")
        payload = decode_token(token)

        assert payload["sub"] == "42"
        assert payload["role"] == "user"
        assert "iat" in payload
        assert "exp" in payload
        # exp всегда строго позже iat
        assert payload["exp"] > payload["iat"]

    def test_admin_role_is_preserved(self) -> None:
        token = create_access_token(sub="7", role="admin")
        payload = decode_token(token)
        assert payload["role"] == "admin"
        assert payload["sub"] == "7"

    def test_decode_invalid_token_raises_value_error(self) -> None:
        with pytest.raises(ValueError):
            decode_token("not.a.real.jwt")

    def test_decode_token_signed_by_other_secret_fails(self) -> None:
        # Подменяем JWT_SECRET и убеждаемся, что подпись больше не сходится.
        from app.core import config as cfg

        original_secret = cfg.settings.JWT_SECRET
        token = create_access_token(sub="1", role="user")
        cfg.settings.JWT_SECRET = original_secret + "-tampered"
        try:
            with pytest.raises(ValueError):
                decode_token(token)
        finally:
            cfg.settings.JWT_SECRET = original_secret

    def test_iat_is_close_to_now(self) -> None:
        before = int(time.time())
        token = create_access_token(sub="1", role="user")
        after = int(time.time())
        payload = decode_token(token)
        # iat в jose декодируется в int (unix timestamp)
        assert before <= int(payload["iat"]) <= after
