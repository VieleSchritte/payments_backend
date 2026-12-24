import uuid

from app.command.base import AsyncCommand
from app.command.payments.errors import PaymentNotFoundError
from app.db.models import Payment
from app.repositories.payments import PaymentRepository


class GetPaymentCommand(AsyncCommand[uuid.UUID, Payment]):
    """Retrieve a payment by its identifier."""

    def __init__(self, repository: PaymentRepository) -> None:
        self.repository = repository

    async def execute(self, payment_id: uuid.UUID) -> Payment:
        payment = await self.repository.get_by_id(payment_id)
        if payment is None:
            raise PaymentNotFoundError(f"Payment with ID {payment_id} not found")
        return payment
