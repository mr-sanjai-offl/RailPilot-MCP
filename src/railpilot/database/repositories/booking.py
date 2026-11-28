"""Booking repository for managing booking records and statuses."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.database.models.booking import Booking, BookingStatus
from railpilot.database.repositories.base import BaseRepository


class BookingRepository(BaseRepository[Booking]):
    """Repository managing train bookings."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Booking, session)

    async def list_by_user_id(self, user_id: uuid.UUID, limit: int = 50) -> Sequence[Booking]:
        """Fetch all bookings created by a user, newest first."""
        stmt = (
            select(Booking)
            .where(Booking.user_id == user_id)
            .order_by(Booking.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update_status(
        self, booking_id: uuid.UUID, new_status: BookingStatus
    ) -> Booking | None:
        """Update the status of an existing booking."""
        booking = await self.get_by_id(booking_id)
        if booking:
            booking.status = new_status
            await self.session.flush()
            await self.session.refresh(booking)
        return booking
