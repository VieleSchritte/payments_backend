import random

from app.config import settings
from app.db.models import PaymentStatus


class PaymentOutcomeSimulator:
    """Provide the configurable demo outcome for payment processing."""

    def __init__(self, success_probability: float) -> None:
        if not 0 <= success_probability <= 1:
            raise ValueError("success_probability must be between 0 and 1")
        self.success_probability = success_probability

    def resolve(self) -> PaymentStatus:
        """Return a simulated final payment status."""
        if random.random() < self.success_probability:
            return PaymentStatus.SUCCEEDED
        return PaymentStatus.FAILED


payment_outcome_simulator = PaymentOutcomeSimulator(settings.payment_success_probability)
