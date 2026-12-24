# Payments Processing Service

Асинхронный сервис приёма и обработки платежей. Реализован на FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), PostgreSQL, RabbitMQ/FastStream и Alembic. Структура разделяет API, модуль БД (сессии, ORM-модели, репозитории и миграции), брокер, обработчик платежа и отправку webhook. Модуль БД повторяет организационный принцип исходного VPN backend: `lagom/db` с `models/`, `migrations/`, `session.py` и отдельным слоем репозиториев.

## Возможности

- `POST /api/v1/payments` — принимает платёж и возвращает `202 Accepted`.
- `GET /api/v1/payments/{payment_id}` — возвращает состояние платежа.
- `X-API-Key` обязателен для обоих endpoint.
- `Idempotency-Key` уникален; повторный запрос возвращает уже созданный платёж.
- Создание платежа и outbox-события выполняется одной транзакцией PostgreSQL.
- Outbox relay публикует сохранённые события в RabbitMQ и помечает их опубликованными. Если процесс завершится после publish, но до отметки в БД, событие может быть доставлено повторно; обработчик идемпотентен.
- Один FastStream consumer эмулирует платёжный шлюз: задержка 2–5 секунд, 90% успеха и 10% отказа.
- После фиксации результата consumer отправляет webhook. Ошибки webhook приводят к трём попыткам с экспоненциальной задержкой (2 и 4 секунды); после неудачи событие попадает в `payments.dlq`.
- Ошибки обработки события повторяются через TTL-очереди с задержкой 1 и 2 секунды; после третьей попытки сообщение попадает в `payments.dlq`.

## Запуск через Docker Compose

```bash
cp env.example .env
# Измените API_KEY в .env на собственный секрет
docker compose up --build
```

API: http://localhost:8000  
Swagger: http://localhost:8000/docs  
RabbitMQ management: http://localhost:15672 (guest / guest)

Миграции находятся в `app/db/migrations` и применяются автоматически при старте контейнера API (`alembic upgrade head`). Для создания миграции используйте `poetry run alembic revision --autogenerate -m "описание"`.

## Запуск локально через Poetry

Требуются Python 3.12+, PostgreSQL и RabbitMQ.

```bash
poetry install
cp env.example .env
# При локальном запуске поменяйте host в DATABASE_URL и RABBITMQ_URL на localhost
poetry run alembic upgrade head
poetry run uvicorn app.main:app --reload
```

В отдельном терминале запустите consumer:

```bash
poetry run faststream run app.tasks.rabbit.consumer:app
```


## Makefile

Для команд требуется установленный Docker Compose v2; для запуска тестов локально — Poetry и установленные зависимости (`poetry install`).

```bash
make db    # отдельно запустить PostgreSQL
make run   # собрать образы и запустить сервисы в фоне
make stop  # остановить контейнеры, сохранив данные PostgreSQL
make dump  # сохранить dump БД в dumps/
make test  # запустить pytest
```

`make db` запускает только PostgreSQL; если контейнер уже работает, команда не перезапускает его. `make run` сначала проверяет/запускает PostgreSQL, затем запускает RabbitMQ и API с consumer. При этом команды запуска API и consumer используют `--no-deps`, поэтому работающий контейнер PostgreSQL не затрагивается и не перезапускается. `make dump` выполняется для уже запущенного контейнера PostgreSQL. Параметры подключения к контейнеру по умолчанию: база `payments`, пользователь `payments`; их можно переопределить, например: `make dump DB_NAME=payments DB_USER=payments`.

## API

Создание платежа:

```bash
curl -X POST http://localhost:8000/api/v1/payments \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: replace-with-a-long-random-secret' \
  -H 'Idempotency-Key: order-10001' \
  -d '{"amount":"1250.50","currency":"RUB","description":"Order 10001","metadata":{"order_id":10001},"webhook_url":"https://example.com/webhooks/payment"}'
```

Ответ `202`:

```json
{
  "payment_id": "c7c1fdf0-cd14-4b67-9ef0-21df7f1c47d2",
  "status": "pending",
  "created_at": "2026-12-24T09:00:00Z"
}
```

Получение статуса:

```bash
curl http://localhost:8000/api/v1/payments/c7c1fdf0-cd14-4b67-9ef0-21df7f1c47d2 \
  -H 'X-API-Key: replace-with-a-long-random-secret'
```

Webhook отправляется методом POST с JSON:

```json
{
  "payment_id": "c7c1fdf0-cd14-4b67-9ef0-21df7f1c47d2",
  "status": "succeeded",
  "amount": "1250.50",
  "currency": "RUB",
  "processed_at": "2026-12-24T09:00:04Z"
}
```

## Очереди RabbitMQ

| Очередь | Назначение |
|---|---|
| `payments.new` | Основная очередь новых платежей |
| `payments.retry.1` | Первая повторная попытка, TTL 1 секунда |
| `payments.retry.2` | Вторая повторная попытка, TTL 2 секунды |
| `payments.dlq` | Сообщения, исчерпавшие попытки; в том числе не доставленные webhook |

## Структура проекта

```text
app/
  api/
    dependencies.py             # общие HTTP dependencies (X-API-Key)
    schemas/payments.py         # входные и выходные API-схемы
    v1/api.py                   # сборка роутера версии API
    v1/endpoints/payments.py    # тонкие HTTP endpoints
  command/
    base.py                     # базовый AsyncCommand
    payments/                   # use cases и DTO
  db/
    session.py                  # SessionManager, session factory, транзакции
    models/                     # SQLAlchemy ORM models и Base
    migrations/                 # Alembic env.py и versions/
  repositories/                 # SQL-запросы и persistence operations
  services/
    payments/                   # обработка и симуляция результата платежа
    outbox/                     # создание интеграционных событий
    webhooks/                   # интерфейс notifier и доставка callback
    retry.py                    # единая политика числа попыток и backoff
  tasks/rabbit/                 # consumer, retry/DLQ orchestration и outbox relay
  broker.py                     # RabbitMQ topology
  config.py                     # Pydantic Settings
  container.py                  # composition root
  main.py                       # FastAPI application/lifespan
```

## Примечания по гарантиям доставки

Outbox устраняет потерю события между commit платежа и отправкой в брокер. RabbitMQ publisher confirms и durable queues обеспечивают надёжную публикацию. Между публикацией в RabbitMQ и обновлением статуса outbox возможна повторная доставка при аварии; поэтому обработчик проверяет состояние платежа в БД и не выполняет финансовую операцию повторно. Внешний webhook по природе HTTP может получить повторный вызов, поэтому получателю рекомендуется дедуплицировать запросы по `payment_id`.


## Архитектура

Структура повторяет основные архитектурные границы исходного `backend`, без переноса его доменной сложности:

- `app/api/v1/endpoints/` — HTTP endpoints: разбор запроса и вызов команд через FastAPI `Depends`.
- `app/api/dependencies.py` — провайдеры команд и API-key dependency; зависимости можно переопределять в тестах.
- `app/command/` — application commands/use cases и DTO.
- `app/services/` — отдельные сервисы обработки платежей, симуляции результата, публикации outbox-событий и доставки webhook через `WebhookNotifier`.
- `app/services/retry.py` — единый источник retry-настроек и экспоненциального backoff для webhook и RabbitMQ.
- `app/repositories/` — слой SQL-запросов и доступа к данным.
- `app/db/` — PostgreSQL-инфраструктура: session manager, ORM models и Alembic migrations.
- `app/tasks/rabbit/` — consumers и outbox relay.
- `app/container.py` — composition root для сборки команд и репозиториев.
- `app/config.py` — конфигурация приложения.

HTTP-транзакции управляются `app/db/session.py`: commit при успешном завершении dependency и rollback при исключении. В фоновых задачах транзакции управляются явно. Создание платежа и outbox-события выполняется в одной транзакции.

### Настройки retry и симуляции

Количество попыток для обработки события и доставки webhook задаётся единым параметром `RETRY_MAX_ATTEMPTS` (по умолчанию `3`). Базовая задержка экспоненциального backoff задаётся через `RETRY_BASE_DELAY_SECONDS` (по умолчанию `1`). TTL retry-очередей формируется из этих настроек: 1, 2, 4 секунды и далее.

Вероятность успешной демо-обработки платежа настраивается параметром `PAYMENT_SUCCESS_PROBABILITY` (по умолчанию `0.9`). Логику определения результата можно заменить отдельным `PaymentOutcomeSimulator`, не меняя `PaymentProcessor`.
