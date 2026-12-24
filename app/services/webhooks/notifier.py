from typing import Protocol

from app.db.models import Payment


class WebhookNotifier(Protocol):
    """Transport-independent contract for payment notifications."""

    async def notify(self, payment: Payment) -> None:
        """Deliver a notification for the processed payment."""
