import asyncio
import logging
import random
from datetime import datetime, timezone
from uuid import UUID

from app.config import settings
from app.db.models import Payment, PaymentStatus
from app.db.session import get_session_manager
from app.repositories import PaymentRepository
from app.services.payments.outcome import PaymentOutcomeSimulator, payment_outcome_simulator

logger = logging.getLogger(__name__)


class PaymentProcessor:
    """Apply the payment state transition and persist its result."""

    def __init__(self, outcome_simulator: PaymentOutcomeSimulator) -> None:
        self.outcome_simulator = outcome_simulator

    async def process(self, payment_id: UUID) -> Payment:
        """Apply the pending-to-final transition and return the persisted payment."""
        async with get_session_manager().session_maker() as session:
            repository = PaymentRepository(session)
            payment = await repository.get_for_update(payment_id)
            if payment is None:
                raise LookupError(f"Payment {payment_id} does not exist")

            if payment.status == PaymentStatus.PENDING:
                await asyncio.sleep(
                    random.uniform(
                        settings.payment_min_delay_seconds,
                        settings.payment_max_delay_seconds,
                    )
                )
                new_status = self.outcome_simulator.resolve()
                await repository.mark_processed(
                    payment,
                    new_status,
                    datetime.now(timezone.utc),
                )
                logger.info(
                    "Payment transitioned",
                    extra={
                        "payment_id": str(payment_id),
                        "from_status": PaymentStatus.PENDING.value,
                        "to_status": new_status.value,
                    },
                )
            else:
                logger.info(
                    "Payment already processed, skipping re-processing",
                    extra={"payment_id": str(payment_id), "status": payment.status.value},
                )
            await session.commit()
            await session.refresh(payment)
            return payment


payment_processor = PaymentProcessor(payment_outcome_simulator)
