"""Preference repository for user configuration and travel preferences."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.database.models.preference import Preference
from railpilot.database.repositories.base import BaseRepository


class PreferenceRepository(BaseRepository[Preference]):
    """Repository managing User Preferences."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Preference, session)

    async def get_by_user_and_key(self, user_id: uuid.UUID, key: str) -> Preference | None:
        """Find a preference by user ID and setting key."""
        stmt = select(Preference).where(Preference.user_id == user_id, Preference.key == key)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def list_by_user_id(self, user_id: uuid.UUID) -> Sequence[Preference]:
        """Fetch all preferences stored for a user."""
        stmt = (
            select(Preference).where(Preference.user_id == user_id).order_by(Preference.key.asc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def set_preference(self, user_id: uuid.UUID, key: str, value: str) -> Preference:
        """Create or update a preference for a user."""
        pref = await self.get_by_user_and_key(user_id, key)
        if pref:
            pref.value = value
            await self.session.flush()
            await self.session.refresh(pref)
            return pref
        new_pref = Preference(user_id=user_id, key=key, value=value)
        return await self.add(new_pref)
