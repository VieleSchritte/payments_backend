import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.db.models import Currency, Payment, PaymentStatus
from app.repositories.base import SQLAlchemyRepository


class PaymentRepository(SQLAlchemyRepository[Payment]):
    """Database operations for payment records."""

    model = Payment

    async def get_by_id(self, payment_id: uuid.UUID) -> Payment | None:
        return await self.session.get(Payment, payment_id)

    async def get_by_idempotency_key(self, key: str) -> Payment | None:
        statement = select(Payment).where(Payment.idempotency_key == key)
        return await self.session.scalar(statement)

    async def create_idempotent(
        self,
        *,
        amount: Decimal,
        currency: Currency,
        description: str | None,
        metadata: dict[str, Any] | None,
        idempotency_key: str,
        webhook_url: str,
    ) -> tuple[Payment, bool]:
        """Insert once and return (payment, created); caller owns transaction."""
        statement = (
            insert(Payment)
            .values(
                amount=amount,
                currency=currency,
                description=description,
                metadata_=metadata,
                idempotency_key=idempotency_key,
                webhook_url=webhook_url,
                status=PaymentStatus.PENDING,
            )
            .on_conflict_do_nothing(index_elements=[Payment.idempotency_key])
            .returning(Payment)
        )

        payment = (await self.session.scalars(statement)).one_or_none()
        if payment is not None:
            await self.session.flush()
            return payment, True

        existing = await self.get_by_idempotency_key(idempotency_key)
        if existing is None:
            raise RuntimeError("Idempotent insert conflicted but no payment was found")

        return existing, False

    async def get_for_update(self, payment_id: uuid.UUID) -> Payment | None:
        statement = select(Payment).where(Payment.id == payment_id).with_for_update()
        return await self.session.scalar(statement)

    async def mark_processed(
        self,
        payment: Payment,
        status: PaymentStatus,
        processed_at: datetime,
    ) -> Payment:
        payment.status = status
        payment.processed_at = processed_at
        await self.session.flush()
        return payment
