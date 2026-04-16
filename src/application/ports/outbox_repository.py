from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass
class OutboxMessage:
    id: UUID
    event_type: str
    payload: dict[str, Any]
    created_at: datetime
    sent_at: datetime | None = None


class OutboxRepository(ABC):
    @abstractmethod
    async def add(self, message: OutboxMessage) -> None: ...

    @abstractmethod
    async def fetch_unsent(self, limit: int = 100) -> list[OutboxMessage]: ...

    @abstractmethod
    async def mark_sent(self, message_id: UUID) -> None: ...
