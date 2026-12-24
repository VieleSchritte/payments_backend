import asyncio
import logging

from app.broker import DLQ_QUEUE, broker
from app.db.models import Payment
from app.services.retry import RetryPolicy, retry_policy
from app.services.webhooks.notifier import WebhookNotifier
from app.services.webhooks.sender import HttpWebhookNotifier


logger = logging.getLogger(__name__)


class WebhookDeliveryService:
    """Own webhook retry and dead-letter handling."""

    def __init__(self, notifier: WebhookNotifier, retry_policy: RetryPolicy) -> None:
        self.notifier = notifier
        self.retry_policy = retry_policy

    async def deliver(self, payment: Payment) -> None:
        last_error: Exception | None = None
        for attempt in range(1, self.retry_policy.max_attempts + 1):
            try:
                await self.notifier.notify(payment)
                logger.info(
                    "Webhook delivered",
                    extra={"payment_id": str(payment.id), "attempt": attempt},
                )
                return
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "Webhook delivery failed",
                    extra={"payment_id": str(payment.id), "attempt": attempt},
                    exc_info=True,
                )
                if attempt < self.retry_policy.max_attempts:
                    await asyncio.sleep(self.retry_policy.delay(attempt))

        logger.error(
            "Webhook delivery exhausted retries, moving to dead letter queue",
            extra={"payment_id": str(payment.id), "attempts": self.retry_policy.max_attempts},
        )
        await broker.publish(
            {
                "payment_id": str(payment.id),
                "event": "webhook.delivery_failed",
                "error": str(last_error),
            },
            queue=DLQ_QUEUE,
            persist=True,
        )


webhook_delivery_service = WebhookDeliveryService(
    notifier=HttpWebhookNotifier(),
    retry_policy=retry_policy,
)
