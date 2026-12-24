from dataclasses import replace
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.command.payments import (
    CreatePaymentCommand,
    IdempotencyConflictError,
    InvalidIdempotencyKeyError,
)
from app.command.payments.create_payment.dto import CreatePaymentDTO
from app.db.models import Currency


@pytest.fixture
def payment_dto() -> CreatePaymentDTO:
    return CreatePaymentDTO(
        amount=Decimal("12.50"),
        currency=Currency.RUB,
        description="Order payment",
        metadata={"order_id": "order-1"},
        idempotency_key="key-123",
        webhook_url="https://example.com/webhook",
    )


@pytest.fixture
def payment() -> SimpleNamespace:
    return SimpleNamespace(
        id="payment-1",
        amount=Decimal("12.50"),
        currency=Currency.RUB,
        description="Order payment",
        metadata_={"order_id": "order-1"},
        webhook_url="https://example.com/webhook",
    )


@pytest.fixture
def command_dependencies():
    repository = SimpleNamespace(create_idempotent=AsyncMock())
    publisher = SimpleNamespace(publish_payment_created=AsyncMock())
    return repository, publisher


async def test_create_payment_publishes_event_for_new_payment(
    payment_dto, payment, command_dependencies
) -> None:
    repository, publisher = command_dependencies
    repository.create_idempotent.return_value = (payment, True)
    command = CreatePaymentCommand(repository, publisher)

    result = await command.execute(payment_dto)

    assert result is payment
    repository.create_idempotent.assert_awaited_once()
    publisher.publish_payment_created.assert_awaited_once_with(payment.id)


async def test_create_payment_does_not_publish_event_for_duplicate(
    payment_dto, payment, command_dependencies
) -> None:
    repository, publisher = command_dependencies
    repository.create_idempotent.return_value = (payment, False)
    command = CreatePaymentCommand(repository, publisher)

    result = await command.execute(payment_dto)

    assert result is payment
    publisher.publish_payment_created.assert_not_awaited()


async def test_create_payment_rejects_reused_key_with_different_payload(
    payment_dto, payment, command_dependencies
) -> None:
    repository, publisher = command_dependencies
    payment.amount = Decimal("99.00")
    repository.create_idempotent.return_value = (payment, False)
    command = CreatePaymentCommand(repository, publisher)

    with pytest.raises(IdempotencyConflictError):
        await command.execute(payment_dto)

    publisher.publish_payment_created.assert_not_awaited()


async def test_create_payment_rejects_blank_idempotency_key(
    payment_dto, command_dependencies
) -> None:
    repository, publisher = command_dependencies
    payment_dto = replace(payment_dto, idempotency_key="   ")
    command = CreatePaymentCommand(repository, publisher)

    with pytest.raises(InvalidIdempotencyKeyError):
        await command.execute(payment_dto)

    repository.create_idempotent.assert_not_awaited()
    publisher.publish_payment_created.assert_not_awaited()


async def test_create_payment_strips_idempotency_key_before_persistence(
    payment_dto, payment, command_dependencies
) -> None:
    repository, publisher = command_dependencies
    repository.create_idempotent.return_value = (payment, True)
    payment_dto = CreatePaymentDTO(
        amount=payment_dto.amount,
        currency=payment_dto.currency,
        description=payment_dto.description,
        metadata=payment_dto.metadata,
        idempotency_key="  key-123  ",
        webhook_url=payment_dto.webhook_url,
    )
    command = CreatePaymentCommand(repository, publisher)

    await command.execute(payment_dto)

    assert repository.create_idempotent.await_args.kwargs["idempotency_key"] == "key-123"
