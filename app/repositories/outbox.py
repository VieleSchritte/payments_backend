from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import select

from app.db.models import OutboxMessage, OutboxStatus
from app.repositories.base import SQLAlchemyRepository


class OutboxRepository(SQLAlchemyRepository[OutboxMessage]):
    """Persistence operations for transactional outbox messages."""

    model = OutboxMessage

    async def add_payment_created(self, payment_id: UUID) -> OutboxMessage:
        message = OutboxMessage(
            payment_id=payment_id,
            event_type="payments.new",
            payload={"payment_id": str(payment_id), "attempt": 1},
        )
        self.session.add(message)
        await self.session.flush()
        return message

    async def claim_pending(self, limit: int = 100) -> Sequence[OutboxMessage]:
        statement = (
            select(OutboxMessage)
            .where(OutboxMessage.status == OutboxStatus.PENDING)
            .order_by(OutboxMessage.created_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        result = await self.session.scalars(statement)
        return list(result.all())

    async def mark_published(
        self,
        messages: Sequence[OutboxMessage],
        published_at: datetime,
    ) -> None:
        for message in messages:
            message.status = OutboxStatus.PUBLISHED
            message.published_at = published_at
        await self.session.flush()
