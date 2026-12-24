from typing import Generic, TypeVar
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase


ModelT = TypeVar("ModelT", bound=DeclarativeBase)


class SQLAlchemyRepository(Generic[ModelT]):
    """Base class for repositories backed by an AsyncSession."""
    model: type[ModelT]
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
