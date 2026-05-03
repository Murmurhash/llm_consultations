"""Юнит-тесты валидатора JWT в Bot Service."""

import pytest

from app.core.jwt import decode_and_validate


class TestDecodeAndValidate:
    def test_valid_token_returns_payload(self, make_token) -> None:
        token = make_token(sub="42", role="admin")
        payload = decode_and_validate(token)
        assert payload["sub"] == "42"
        assert payload["role"] == "admin"

    def test_garbage_string_raises(self) -> None:
        with pytest.raises(ValueError, match="Invalid token"):
            decode_and_validate("not.a.jwt.at.all")

    def test_expired_token_raises(self, make_token) -> None:
        token = make_token(expired=True)
        with pytest.raises(ValueError, match="Invalid token"):
            decode_and_validate(token)

    def test_token_without_sub_is_rejected(self, make_token) -> None:
        token = make_token(sub=None)
        with pytest.raises(ValueError, match="sub"):
            decode_and_validate(token)
