import logging

from app.command.base import AsyncCommand
from app.command.payments.create_payment.dto import CreatePaymentDTO
from app.command.payments.errors import IdempotencyConflictError, InvalidIdempotencyKeyError
from app.db.models import Payment
from app.repositories.payments import PaymentRepository
from app.services.outbox.publisher import OutboxPublisher

logger = logging.getLogger(__name__)


class CreatePaymentCommand(AsyncCommand[CreatePaymentDTO, Payment]):
    """Create a payment and enqueue its processing event."""

    def __init__(
        self,
        payment_repository: PaymentRepository,
        outbox_publisher: OutboxPublisher,
    ) -> None:
        self.payment_repository = payment_repository
        self.outbox_publisher = outbox_publisher

    async def execute(self, data: CreatePaymentDTO) -> Payment:
        """Validate idempotency, persist the payment and enqueue new payments."""
        idempotency_key = data.idempotency_key.strip()
        if not idempotency_key:
            raise InvalidIdempotencyKeyError("Idempotency-Key must not be blank")

        payment, is_created = await self.payment_repository.create_idempotent(
            amount=data.amount,
            currency=data.currency,
            description=data.description,
            metadata=data.metadata,
            idempotency_key=idempotency_key,
            webhook_url=data.webhook_url,
        )

        if not is_created and (
            payment.amount != data.amount
            or payment.currency != data.currency
            or payment.description != data.description
            or payment.metadata_ != data.metadata
            or payment.webhook_url != data.webhook_url
        ):
            logger.warning(
                "Idempotency key reused with a different payload",
                extra={"idempotency_key": idempotency_key, "payment_id": str(payment.id)},
            )
            raise IdempotencyConflictError(
                "Idempotency-Key has already been used with a different payment payload"
            )

        if is_created:
            await self.outbox_publisher.publish_payment_created(payment.id)
            logger.info(
                "Payment created",
                extra={"payment_id": str(payment.id), "idempotency_key": idempotency_key},
            )
        else:
            logger.info(
                "Idempotent replay returned existing payment",
                extra={"payment_id": str(payment.id), "idempotency_key": idempotency_key},
            )
        return payment
