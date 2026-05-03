# Двухсервисная система LLM-консультаций

Итоговый проект сессии: распределённая система из двух независимых
сервисов, связанных только через JWT-токен.

* **Auth Service** — регистрация, вход, выпуск JWT (FastAPI + SQLite).
* **Bot Service** — Telegram-бот, защищённый JWT; очередь задач RabbitMQ;
  Celery-воркер, который ходит в OpenRouter API.

## Архитектура

Система намеренно разделена на два **логически и технически независимых**
компонента. Auth Service отвечает только за пользователей и токены; он
ничего не знает про Telegram. Bot Service не хранит пользователей, не
ходит в чужую БД и не выпускает JWT — он только проверяет подпись и
срок действия токена, выданного Auth Service.

Запросы к LLM не выполняются прямо в обработчиках Telegram. Вместо
этого бот публикует задачу в очередь RabbitMQ, а Celery-воркер забирает
её, дёргает OpenRouter и отправляет ответ пользователю через Telegram
Bot HTTP API. Это держит бота отзывчивым: длинные ответы LLM не
блокируют обработку новых сообщений.

```
┌──────────┐  HTTPS   ┌────────────────┐
│  Client  │ ───────▶ │  Auth Service  │  ──── SQLite (users, password_hash)
│ (Swagger)│          │   (FastAPI)    │
└──────────┘          └────────────────┘
                              │  JWT (HS256)
                              ▼
┌──────────┐  Telegram   ┌────────────────┐   AMQP    ┌──────────┐
│   User   │ ─────────▶  │   Bot (aiogram)│ ────────▶ │ RabbitMQ │
└──────────┘             └────────────────┘           └──────────┘
                              │  Redis (token:<tg_user_id>)            │
                              ▼                                        ▼
                          ┌───────┐    HTTPS    ┌──────────────┐   Celery
                          │ Redis │             │ Celery worker│ ◀──────
                          └───────┘             │  (OpenRouter)│
                                                └──────────────┘
                                                       │
                                                       ▼
                                                Telegram Bot API
```

## Сервисы и их назначение

### Auth Service (FastAPI)

Веб-API управления пользователями и выпуском JWT. Swagger-UI доступен
по адресу `http://localhost:8000/docs`.

| Эндпоинт         | Метод | Описание                                       |
| ---------------- | ----- | ---------------------------------------------- |
| `/auth/register` | POST  | Регистрация (email + password). Возвращает JWT. |
| `/auth/login`    | POST  | OAuth2-form-вход. Возвращает JWT.              |
| `/auth/me`       | GET   | Профиль пользователя по JWT в заголовке.       |
| `/health`        | GET   | Liveness-проверка для docker-healthcheck.      |

* JWT содержит `sub`, `role`, `iat`, `exp` и подписан HS256.
* Пароли хранятся только в виде bcrypt-хеша (`passlib`).
* БД — SQLite через `aiosqlite` + SQLAlchemy 2.x async.
* Это **единственное** место, где создаются и выпускаются токены.

### Bot Service (aiogram + Celery)

Telegram-бот с авторизацией по JWT. Не содержит регистрации и логина.

* `/start` — приветствие и краткий гайд.
* `/token <JWT>` — валидирует токен и сохраняет его в Redis под
  ключом `token:<tg_user_id>`.
* Любой текст — проверяет JWT в Redis, публикует задачу
  `llm_request.delay(chat_id, prompt)` в RabbitMQ и отвечает
  «Запрос принят. Ответ придёт следующим сообщением.»
* Celery-воркер обрабатывает задачу: вызывает OpenRouter, получает
  ответ LLM и отправляет его пользователю через Telegram Bot API.

### Инфраструктура

| Компонент        | Роль                                                   |
| ---------------- | ------------------------------------------------------ |
| **RabbitMQ**     | Брокер задач Celery. Принимает задачи, отдаёт воркеру. |
| **Redis**        | Backend результатов Celery + хранилище JWT по `tg_user_id`. |
| **Celery worker**| Асинхронная обработка LLM-запросов через OpenRouter.   |

## Сценарий работы пользователя

1. Пользователь регистрируется в Swagger Auth Service
   (`http://localhost:8000/docs`), e-mail задаётся в формате
   `surname@email.com`.
2. Auth Service возвращает JWT.
3. Пользователь пишет боту в Telegram `/start` — бот объясняет
   порядок работы.
4. Пользователь пишет `/token <JWT>` — бот валидирует подпись и срок
   действия токена и сохраняет его в Redis как `token:<tg_user_id>`.
5. Пользователь шлёт текстовый вопрос — бот проверяет токен, кладёт
   задачу в RabbitMQ и отвечает «Запрос принят».
6. Celery-воркер забирает задачу, идёт в OpenRouter и отправляет
   ответ пользователю в Telegram.
7. Если токена нет, он истёк или невалиден — бот отказывает в
   доступе и просит пройти авторизацию через Auth Service.

## Запуск

### Зависимости

* Docker и Docker Compose
* [`uv`](https://docs.astral.sh/uv/) — для локальных тестов
* Telegram-бот, созданный через [@BotFather](https://t.me/BotFather)
* API-ключ [OpenRouter](https://openrouter.ai/)

### 1. Подготовка переменных окружения

```bash
cp auth_service/.env.example auth_service/.env
cp bot_service/.env.example bot_service/.env
```

В `auth_service/.env` обязательно задайте `JWT_SECRET` — длинную
случайную строку.

В `bot_service/.env` нужно заполнить:

```
TELEGRAM_BOT_TOKEN=токен_от_BotFather
JWT_SECRET=тот_же_секрет_что_и_в_auth_service
OPENROUTER_API_KEY=ваш_ключ_openrouter
```

> **Важно:** `JWT_SECRET` должен совпадать в обоих сервисах, иначе
> Bot Service не сможет проверить подпись токенов, выданных Auth Service.

### 2. Запуск через Docker Compose

```bash
docker compose up --build
```

После запуска будут доступны:

| Что                     | Где                                               |
| ----------------------- | ------------------------------------------------- |
| Swagger Auth Service    | http://localhost:8000/docs                        |
| RabbitMQ Management     | http://localhost:15672 (guest / guest)            |
| Bot Service health      | http://localhost:8001/health                      |

### 3. Остановка

```bash
docker compose down
```

## Тестирование

Все тесты проходят локально — без Docker, без Redis и без RabbitMQ.
Все внешние зависимости мокаются (`fakeredis`, `pytest-mock`, `respx`).

### Auth Service

```bash
cd auth_service
uv sync
uv run ruff check app/ tests/
uv run pytest -v
```

* **unit** — bcrypt (хеш ≠ пароль, верификация правильного/неправильного
  пароля, два хеша одного пароля различаются), JWT (структура токена,
  поля `sub`/`role`/`iat`/`exp`, ошибка при битой подписи).
* **integration** — полный поток `register → login → me` через
  `httpx.AsyncClient` поверх `ASGITransport`, in-memory SQLite, негативные
  сценарии (409 при дубле, 401 при неправильном пароле, 401 без токена).

### Bot Service

```bash
cd bot_service
uv sync
uv run ruff check app/ tests/
uv run pytest -v
```

* **unit** — валидатор JWT (валидный, битый, истёкший, без `sub`).
* **mock** — Telegram-обработчики поверх `fakeredis` и `pytest-mock`:
  команда `/token` сохраняет валидный токен и отклоняет невалидный;
  обычный текст без токена отказывает в доступе; обычный текст с
  валидным токеном вызывает `llm_request.delay(...)` с правильными
  аргументами; истёкший токен отвергается.
* **integration** — клиент OpenRouter с перехватом HTTP через `respx`:
  успешный ответ, ошибка API, неожиданный формат ответа.

## Скриншоты

Скриншоты хранятся в `docs/images/`. Если папка пуста — соберите
проект и сделайте свои скриншоты по списку ниже:

### Swagger Auth Service

#### Регистрация (`POST /auth/register`)

![Регистрация](docs/images/auth.png)

#### Логин (`POST /auth/login`)

![Логин](docs/images/login.png)

#### Профиль (`GET /auth/me`)

![Профиль](docs/images/me.png)

### Telegram-бот

#### Отправка JWT-токена

![Токен](docs/images/bot-token.png)

#### Запрос к LLM и ответ

![Сообщение](docs/images/bot-message.png)

### RabbitMQ Management

#### Очереди и активные consumers

![RabbitMQ](docs/images/rabbitmq.png)

### pytest

![Тесты](docs/images/pytest.png)

## Структура репозитория

```
.
├── auth_service/
│   ├── app/
│   │   ├── api/           # Тонкие FastAPI-роуты и зависимости
│   │   ├── core/          # config, security (bcrypt, JWT), exceptions
│   │   ├── db/            # Base, engine/session, ORM-модели
│   │   ├── repositories/  # Слой доступа к БД (без бизнес-логики)
│   │   ├── schemas/       # Pydantic-схемы
│   │   ├── usecases/      # Бизнес-логика (register/login/me)
│   │   └── main.py        # Сборка приложения, lifespan, /health
│   ├── tests/             # unit + integration
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── pytest.ini
│
├── bot_service/
│   ├── app/
│   │   ├── bot/           # aiogram dispatcher и handlers
│   │   ├── core/          # config, валидатор JWT
│   │   ├── infra/         # redis-клиент, celery_app
│   │   ├── services/      # клиент OpenRouter
│   │   ├── tasks/         # Celery-задача llm_request
│   │   ├── main.py        # FastAPI-shell с /health
│   │   └── run_bot.py     # entrypoint long-polling
│   ├── tests/             # unit + mock + integration
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── pytest.ini
│
├── docs/images/           # Скриншоты для отчёта
├── docker-compose.yml
└── README.md
```
