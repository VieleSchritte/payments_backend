import logging
from uuid import UUID

from faststream import FastStream

from app.broker import DLQ_QUEUE, PAYMENTS_QUEUE, RETRY_QUEUES, broker
from app.logging_config import configure_logging
from app.services.payments.payment_processor import payment_processor
from app.services.retry import retry_policy
from app.services.webhooks.delivery import webhook_delivery_service

configure_logging()
logger = logging.getLogger(__name__)
app = FastStream(broker)


@broker.subscriber(PAYMENTS_QUEUE)
async def handle_payment_event(event: dict) -> None:
    payment_id = UUID(event["payment_id"])
    attempt = int(event.get("attempt", 1))
    logger.info(
        "Payment event received",
        extra={"payment_id": str(payment_id), "attempt": attempt},
    )

    try:
        payment = await payment_processor.process(payment_id)
    except Exception as exc:
        logger.exception(
            "Payment event processing failed",
            extra={"payment_id": str(payment_id), "attempt": attempt},
        )
        if attempt < retry_policy.max_attempts:
            logger.warning(
                "Scheduling payment event retry",
                extra={
                    "payment_id": str(payment_id),
                    "attempt": attempt,
                    "next_attempt": attempt + 1,
                },
            )
            await broker.publish(
                {"payment_id": str(payment_id), "attempt": attempt + 1},
                queue=RETRY_QUEUES[attempt - 1],
                persist=True,
            )
        else:
            logger.error(
                "Payment event moved to dead letter queue",
                extra={"payment_id": str(payment_id), "attempt": attempt},
            )
            await broker.publish(
                {
                    **event,
                    "event": "payment.processing_failed",
                    "error": str(exc),
                },
                queue=DLQ_QUEUE,
                persist=True,
            )
        return

    logger.info(
        "Payment processed",
        extra={"payment_id": str(payment_id), "status": payment.status.value},
    )
    await webhook_delivery_service.deliver(payment)
