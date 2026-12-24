from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import get_create_payment_command, get_get_payment_command, verify_api_key
from app.api.exception_handlers import register_exception_handlers
from app.api.v1.endpoints.payments import router
from app.db.models import Currency, PaymentStatus


def make_client():
    payment_id = uuid4()
    payment = SimpleNamespace(
        id=payment_id,
        amount=Decimal("12.50"),
        currency=Currency.RUB,
        description="Order payment",
        metadata_={"order_id": "order-1"},
        status=PaymentStatus.PENDING,
        idempotency_key="key-123",
        webhook_url="https://example.com/webhook",
        created_at=datetime.now(timezone.utc),
        processed_at=None,
    )
    create_command = SimpleNamespace(execute=AsyncMock(return_value=payment))
    get_command = SimpleNamespace(execute=AsyncMock(return_value=payment))

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[verify_api_key] = lambda: None
    app.dependency_overrides[get_create_payment_command] = lambda: create_command
    app.dependency_overrides[get_get_payment_command] = lambda: get_command
    return TestClient(app), payment, create_command, get_command


def test_create_payment_api_returns_accepted_and_passes_dto():
    client, payment, command, _ = make_client()
    response = client.post(
        "/api/v1/payments",
        headers={"X-API-Key": "test", "Idempotency-Key": " key-123 "},
        json={
            "amount": "12.50",
            "currency": "RUB",
            "description": "Order payment",
            "metadata": {"order_id": "order-1"},
            "webhook_url": "https://example.com/webhook",
        },
    )

    assert response.status_code == 202
    assert response.json()["payment_id"] == str(payment.id)
    assert response.json()["status"] == "pending"
    command.execute.assert_awaited_once()
    dto = command.execute.await_args.args[0]
    assert dto.amount == Decimal("12.50")
    assert dto.currency is Currency.RUB
    assert dto.idempotency_key == " key-123 "
    assert dto.webhook_url == "https://example.com/webhook"


def test_get_payment_api_returns_payment_representation():
    client, payment, _, command = make_client()
    response = client.get(
        f"/api/v1/payments/{payment.id}",
        headers={"X-API-Key": "test"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(payment.id)
    assert response.json()["metadata"] == {"order_id": "order-1"}
    assert response.json()["amount"] == "12.50"
    command.execute.assert_awaited_once_with(payment.id)
