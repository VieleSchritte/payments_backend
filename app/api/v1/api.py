from fastapi import APIRouter
from app.api.v1.endpoints.payments import router as payments_router


v1_router = APIRouter()
v1_router.include_router(payments_router)
