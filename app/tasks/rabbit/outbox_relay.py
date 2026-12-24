import asyncio
import logging
from datetime import datetime, timezone

from app.broker import PAYMENTS_QUEUE, broker
from app.config import settings
from app.db.session import get_session_manager
from app.repositories import OutboxRepository


logger = logging.getLogger(__name__)


async def publish_pending_batch(batch_size: int = 100) -> int:
    """Publish a batch of pending outbox messages and mark confirmed messages."""
    async with get_session_manager().session_maker() as session:
        repository = OutboxRepository(session)
        messages = await repository.claim_pending(batch_size)
        if not messages:
            return 0

        published = []
        for message in messages:
            try:
                await broker.publish(
                    message.payload,
                    queue=PAYMENTS_QUEUE,
                    persist=True,
                )
                published.append(message)
            except Exception:
                logger.exception(
                    "Outbox publish failed",
                    extra={"outbox_id": str(message.id)},
                )
                break

        if published:
            await repository.mark_published(published, datetime.now(timezone.utc))
            await session.commit()
            logger.info("Outbox batch published", extra={"count": len(published)})
        else:
            await session.rollback()

        return len(published)


async def run_outbox_relay(stop_event: asyncio.Event) -> None:
    """Poll the outbox until the supplied stop event is set."""
    while not stop_event.is_set():
        try:
            await publish_pending_batch()
        except Exception:
            logger.exception("Outbox relay iteration failed")

        try:
            await asyncio.wait_for(
                stop_event.wait(),
                timeout=settings.outbox_poll_interval_seconds,
            )
        except TimeoutError:
            continue
