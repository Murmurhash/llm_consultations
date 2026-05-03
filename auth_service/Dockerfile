FROM python:3.12-slim

WORKDIR /app

# uv устанавливается копированием бинарника из официального образа
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Сначала устанавливаем зависимости — это слой, который кешируется,
# пока pyproject.toml не меняется.
COPY pyproject.toml ./
RUN uv sync --no-dev

# Копируем исходный код приложения
COPY . .

# Каталог для SQLite-базы (монтируется как volume в docker-compose)
RUN mkdir -p /app/data

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
