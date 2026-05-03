"""Интеграционные тесты клиента OpenRouter."""

import httpx
import pytest
import respx

from app.services.openrouter_client import call_openrouter


class TestOpenRouterClient:
    @respx.mock
    async def test_successful_call_returns_text(self) -> None:
        route = respx.post(
            "https://openrouter.ai/api/v1/chat/completions"
        ).mock(
            return_value=httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": "Толстой жил с 1828 по 1910 год."}}
                    ]
                },
            )
        )

        result = await call_openrouter("Когда жил Лев Толстой?")

        assert result == "Толстой жил с 1828 по 1910 год."
        # Удостоверились, что HTTP-вызов вообще был сделан
        assert route.called
        # И что полезная нагрузка содержит наш prompt
        request = route.calls.last.request
        assert b"\"content\":" in request.content
        assert b"\"model\":" in request.content

    @respx.mock
    async def test_non_200_raises_runtime_error(self) -> None:
        respx.post("https://openrouter.ai/api/v1/chat/completions").mock(
            return_value=httpx.Response(500, text="boom")
        )
        with pytest.raises(RuntimeError, match="OpenRouter API error"):
            await call_openrouter("anything")

    @respx.mock
    async def test_unexpected_payload_raises_runtime_error(self) -> None:
        respx.post("https://openrouter.ai/api/v1/chat/completions").mock(
            return_value=httpx.Response(200, json={"weird": "shape"})
        )
        with pytest.raises(RuntimeError, match="Unexpected"):
            await call_openrouter("anything")
