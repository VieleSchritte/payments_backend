from faststream.rabbit import RabbitBroker, RabbitQueue

from app.config import settings
from app.services.retry import retry_policy


broker = RabbitBroker(
    settings.rabbitmq_url,
    publisher_confirms=True,
    on_return_raises=True,
    max_consumers=1,
)

PAYMENTS_QUEUE = RabbitQueue("payments.new", durable=True)
DLQ_QUEUE = RabbitQueue("payments.dlq", durable=True)
RETRY_QUEUES = tuple(
    RabbitQueue(
        f"payments.retry.{attempt}",
        durable=True,
        arguments={
            "x-message-ttl": int(retry_policy.delay(attempt) * 1000),
            "x-dead-letter-exchange": "",
            "x-dead-letter-routing-key": "payments.new",
        },
    )
    for attempt in range(1, retry_policy.max_attempts)
)


async def ensure_topology() -> None:
    """Declare durable work, retry and dead-letter queues."""
    for queue in (PAYMENTS_QUEUE, DLQ_QUEUE, *RETRY_QUEUES):
        await broker.declare_queue(queue)
