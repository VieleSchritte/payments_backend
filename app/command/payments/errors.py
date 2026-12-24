class PaymentNotFoundError(Exception):
    """Payment not found error"""


class InvalidIdempotencyKeyError(ValueError):
    """Raised when an idempotency key is empty or contains only whitespace."""


class IdempotencyConflictError(Exception):
    """Raised when an idempotency key is reused for a different payment request."""
