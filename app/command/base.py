from abc import ABC, abstractmethod
from typing import Generic, TypeVar


InputT = TypeVar("InputT", contravariant=True)
ResultT = TypeVar("ResultT", covariant=True)


class AsyncCommand(ABC, Generic[InputT, ResultT]):
    """Base contract for asynchronous application commands."""

    @abstractmethod
    async def execute(self, data: InputT) -> ResultT:
        """Execute the command with its input data."""
        raise NotImplementedError
