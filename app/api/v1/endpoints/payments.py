import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, status

from app.api.dependencies import (
    get_create_payment_command,
    get_get_payment_command,
    verify_api_key,
)
from app.api.schemas.payments import PaymentAccepted, PaymentCreate, PaymentResponse
from app.command.payments import CreatePaymentCommand, GetPaymentCommand
from app.command.payments.create_payment.dto import CreatePaymentDTO
from app.db.models import Payment


router = APIRouter(
    prefix="/payments",
    tags=["payments"],
    dependencies=[Depends(verify_api_key)],
)


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=PaymentAccepted)
async def create_payment(
    body: PaymentCreate,
    idempotency_key: Annotated[
        str,
        Header(alias="Idempotency-Key", min_length=1, max_length=255),
    ],
    command: Annotated[CreatePaymentCommand, Depends(get_create_payment_command)],
) -> Payment:
    """Adapt the HTTP request to the application command."""
    data = CreatePaymentDTO(
        amount=body.amount,
        currency=body.currency,
        description=body.description,
        metadata=body.metadata,
        idempotency_key=idempotency_key,
        webhook_url=str(body.webhook_url),
    )
    return await command.execute(data)


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: uuid.UUID,
    command: Annotated[GetPaymentCommand, Depends(get_get_payment_command)],
) -> Payment:
    """Adapt the payment lookup request to the application command."""
    return await command.execute(payment_id)
