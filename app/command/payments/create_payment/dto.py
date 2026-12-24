from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from app.db.models import Currency


@dataclass(frozen=True, slots=True)
class CreatePaymentDTO:
    amount: Decimal
    currency: Currency
    description: str | None
    metadata: dict[str, Any] | None
    idempotency_key: str
    webhook_url: str
