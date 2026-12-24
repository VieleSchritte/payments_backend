from dataclasses import dataclass

from app.config import settings


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """Shared retry limits and exponential-backoff calculation."""

    max_attempts: int
    base_delay_seconds: float

    def delay(self, failed_attempt: int) -> float:
        """Return the delay before the next attempt (first retry uses base delay)."""
        return self.base_delay_seconds * (2 ** (failed_attempt - 1))


retry_policy = RetryPolicy(
    max_attempts=settings.retry_max_attempts,
    base_delay_seconds=settings.retry_base_delay_seconds,
)
