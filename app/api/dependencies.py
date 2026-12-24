import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.command.payments import CreatePaymentCommand, GetPaymentCommand
from app.config import settings
from app.container import ApplicationContainer
from app.db.session import get_session


async def verify_api_key(x_api_key: str = Header(..., alias="X-API-Key")) -> None:
    if not secrets.compare_digest(x_api_key, settings.api_key.get_secret_value()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")


async def get_create_payment_command(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CreatePaymentCommand:
    return ApplicationContainer.create_payment_command(session)


async def get_get_payment_command(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> GetPaymentCommand:
    return ApplicationContainer.get_payment_command(session)
