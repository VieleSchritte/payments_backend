from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from app.db.models import Currency, PaymentStatus
from app.api.schemas.payments import PaymentAccepted, PaymentCreate, PaymentResponse


def test_payment_accepted_maps_model_id_to_payment_id() -> None:
    payment_id = uuid4()
    result = PaymentAccepted.model_validate(
        SimpleNamespace(id=payment_id, status=PaymentStatus.PENDING, created_at=datetime.now(timezone.utc))
    )
    assert result.payment_id == payment_id


def test_payment_response_serializes_metadata_alias() -> None:
    payment = SimpleNamespace(
        id=uuid4(), amount=Decimal("12.30"), currency=Currency.RUB, description="test",
        metadata_={"order_id": 42}, status=PaymentStatus.PENDING, idempotency_key="order-42",
        webhook_url="https://example.com/webhook", created_at=datetime.now(timezone.utc), processed_at=None,
    )
    result = PaymentResponse.model_validate(payment)
    assert result.metadata == {"order_id": 42}
    assert result.model_dump(mode="json")["metadata"] == {"order_id": 42}


def test_payment_create_validates_positive_decimal_and_currency() -> None:
    result = PaymentCreate.model_validate(
        {"amount": "10.25", "currency": "EUR", "webhook_url": "https://example.com/webhook"}
    )
    assert result.amount == Decimal("10.25")
    assert result.currency == Currency.EUR
