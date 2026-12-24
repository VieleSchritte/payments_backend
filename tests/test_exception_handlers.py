from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.exception_handlers import register_exception_handlers
from app.command.payments.errors import (
    IdempotencyConflictError,
    InvalidIdempotencyKeyError,
    PaymentNotFoundError,
)


def make_client() -> TestClient:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/not-found")
    async def not_found():
        raise PaymentNotFoundError("missing")

    @app.get("/conflict")
    async def conflict():
        raise IdempotencyConflictError("payload differs")

    @app.get("/invalid-key")
    async def invalid_key():
        raise InvalidIdempotencyKeyError("key is blank")

    @app.get("/validation/{item_id}")
    async def validation(item_id: int):
        return {"item_id": item_id}

    @app.get("/http-error")
    async def http_error():
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail="Invalid API key",
                            headers={"WWW-Authenticate": "API-Key"})

    @app.get("/unexpected")
    async def unexpected():
        raise RuntimeError("secret internal detail")

    return TestClient(app, raise_server_exceptions=False)


def test_payment_not_found_is_mapped_to_404():
    response = make_client().get("/not-found")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "payment_not_found", "message": "Payment not found"}
    }


def test_idempotency_conflict_is_mapped_to_409():
    response = make_client().get("/conflict")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "idempotency_conflict"


def test_invalid_idempotency_key_is_mapped_to_422():
    response = make_client().get("/invalid-key")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_idempotency_key"


def test_request_validation_uses_common_error_format():
    response = make_client().get("/validation/not-an-int")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert response.json()["error"]["details"]


def test_http_exception_preserves_headers():
    response = make_client().get("/http-error")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "API-Key"
    assert response.json()["error"]["message"] == "Invalid API key"


def test_unexpected_error_does_not_leak_internal_details():
    response = make_client().get("/unexpected")
    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "internal_server_error",
            "message": "An unexpected error occurred",
        }
    }
