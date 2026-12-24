from app.services.retry import RetryPolicy


def test_retry_policy_uses_exponential_backoff() -> None:
    policy = RetryPolicy(max_attempts=3, base_delay_seconds=1.5)

    assert policy.delay(1) == 1.5
    assert policy.delay(2) == 3.0
    assert policy.delay(3) == 6.0
