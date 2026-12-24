import httpx

from app.config import settings
from app.db.models import Payment


class HttpWebhookNotifier:
    """Deliver payment notifications over HTTP."""

    async def notify(self, payment: Payment) -> None:
        payload = {
            "payment_id": str(payment.id),
            "status": payment.status.value,
            "amount": str(payment.amount),
            "currency": payment.currency.value,
            "processed_at": payment.processed_at.isoformat() if payment.processed_at else None,
        }
        async with httpx.AsyncClient(timeout=settings.webhook_timeout_seconds) as client:
            response = await client.post(payment.webhook_url, json=payload)
            response.raise_for_status()
