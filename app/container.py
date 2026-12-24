from sqlalchemy.ext.asyncio import AsyncSession

from app.command.payments import CreatePaymentCommand, GetPaymentCommand
from app.repositories import OutboxRepository, PaymentRepository
from app.services.outbox.publisher import OutboxPublisher


class ApplicationContainer:
    """Composition root for repositories, services and application commands."""

    @staticmethod
    def payment_repository(session: AsyncSession) -> PaymentRepository:
        return PaymentRepository(session)

    @staticmethod
    def outbox_repository(session: AsyncSession) -> OutboxRepository:
        return OutboxRepository(session)

    @classmethod
    def outbox_publisher(cls, session: AsyncSession) -> OutboxPublisher:
        return OutboxPublisher(cls.outbox_repository(session))

    @classmethod
    def create_payment_command(cls, session: AsyncSession) -> CreatePaymentCommand:
        return CreatePaymentCommand(
            payment_repository=cls.payment_repository(session),
            outbox_publisher=cls.outbox_publisher(session),
        )

    @classmethod
    def get_payment_command(cls, session: AsyncSession) -> GetPaymentCommand:
        return GetPaymentCommand(repository=cls.payment_repository(session))
