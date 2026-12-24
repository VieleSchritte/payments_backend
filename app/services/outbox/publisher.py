from uuid import UUID

from app.db.models import OutboxMessage
from app.repositories.outbox import OutboxRepository


class OutboxPublisher:
    """Create integration events within the caller's database transaction."""

    def __init__(self, repository: OutboxRepository) -> None:
        self.repository = repository

    async def publish_payment_created(self, payment_id: UUID) -> OutboxMessage:
        return await self.repository.add_payment_created(payment_id)
