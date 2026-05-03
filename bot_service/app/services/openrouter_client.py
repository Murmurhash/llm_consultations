"""HTTP-клиент к OpenRouter Chat Completions API.

Реализован поверх ``httpx.AsyncClient``. Все ошибки сети и не-200 ответы
превращаются в ``RuntimeError`` с осмысленным сообщением, чтобы
Celery-воркер мог корректно их залогировать и при необходимости
ретраить задачу.
"""

import httpx

from app.core.config import settings


async def call_openrouter(prompt: str) -> str:
    """Отправляет prompt в OpenRouter и возвращает текст ответа модели.

    Параметры:
        prompt: текст вопроса пользователя.

    Возвращает:
        Содержимое ``choices[0].message.content`` из ответа API.

    Поднимает:
        RuntimeError: если API вернул не-200 или формат ответа не тот,
        что ожидается.
    """
    url = f"{settings.OPENROUTER_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        # Эти два заголовка OpenRouter рекомендует ставить, чтобы попадать
        # под рейт-лимиты и аналитику конкретного приложения.
        "HTTP-Referer": settings.OPENROUTER_SITE_URL,
        "X-Title": settings.OPENROUTER_APP_NAME,
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.OPENROUTER_MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(url, json=payload, headers=headers)

    if response.status_code != 200:
        raise RuntimeError(
            f"OpenRouter API error: HTTP {response.status_code} — {response.text}"
        )

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(
            f"Unexpected OpenRouter response format: {data}"
        ) from exc
