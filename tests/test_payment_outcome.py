from app.db.models import PaymentStatus
from app.services.payments.outcome import PaymentOutcomeSimulator


def test_payment_outcome_returns_success_when_random_value_is_below_probability(monkeypatch) -> None:
    monkeypatch.setattr("app.services.payments.outcome.random.random", lambda: 0.2)
    simulator = PaymentOutcomeSimulator(success_probability=0.9)

    assert simulator.resolve() is PaymentStatus.SUCCEEDED


def test_payment_outcome_returns_failure_when_random_value_is_above_probability(monkeypatch) -> None:
    monkeypatch.setattr("app.services.payments.outcome.random.random", lambda: 0.95)
    simulator = PaymentOutcomeSimulator(success_probability=0.9)

    assert simulator.resolve() is PaymentStatus.FAILED
