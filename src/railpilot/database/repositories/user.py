"""User repository for managing user records and lookups."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.database.models.user import User
from railpilot.database.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository managing User records."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(User, session)

    async def get_by_external_id(self, external_user_id: str) -> User | None:
        """Find a user by their chat/platform external user ID."""
        stmt = select(User).where(User.external_user_id == external_user_id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_or_create(
        self, external_user_id: str, display_name: str | None = None
    ) -> tuple[User, bool]:
        """Get an existing user or create a new one."""
        user = await self.get_by_external_id(external_user_id)
        if user:
            return user, False
        new_user = User(external_user_id=external_user_id, display_name=display_name)
        created = await self.add(new_user)
        return created, True
