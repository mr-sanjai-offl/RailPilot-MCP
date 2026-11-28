"""Passenger repository for managing passenger records."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.database.models.passenger import Passenger
from railpilot.database.repositories.base import BaseRepository


class PassengerRepository(BaseRepository[Passenger]):
    """Repository managing Passenger records with user scoping."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Passenger, session)

    async def list_by_user_id(self, user_id: uuid.UUID) -> Sequence[Passenger]:
        """List all passengers registered under a specific user."""
        stmt = (
            select(Passenger)
            .where(Passenger.user_id == user_id)
            .order_by(Passenger.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_id_and_user(
        self, passenger_id: uuid.UUID, user_id: uuid.UUID
    ) -> Passenger | None:
        """Fetch passenger ensuring it belongs to the specified user."""
        stmt = select(Passenger).where(Passenger.id == passenger_id, Passenger.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_ids_and_user(
        self, passenger_ids: list[uuid.UUID], user_id: uuid.UUID
    ) -> Sequence[Passenger]:
        """Fetch multiple passengers ensuring all belong to the specified user."""
        if not passenger_ids:
            return []
        stmt = select(Passenger).where(
            Passenger.id.in_(passenger_ids), Passenger.user_id == user_id
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
