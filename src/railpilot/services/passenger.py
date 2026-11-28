"""Passenger management domain service."""

import logging
import uuid
from collections.abc import Sequence

from railpilot.database.models.passenger import Passenger
from railpilot.database.repositories.passenger import PassengerRepository
from railpilot.database.repositories.user import UserRepository
from railpilot.database.session import DatabaseManager, get_db_manager
from railpilot.exceptions import UnauthorizedResourceError
from railpilot.schemas.passenger import PassengerRead

logger = logging.getLogger(__name__)


class PassengerService:
    """Coordinates passenger persistence, ownership validation, and lookup."""

    def __init__(self, db_manager: DatabaseManager | None = None) -> None:
        self.db_manager = db_manager or get_db_manager()

    async def get_passengers_for_user(self, user_id: uuid.UUID) -> list[PassengerRead]:
        """Fetch all saved passengers belonging strictly to the specified user."""
        async with self.db_manager.session() as session:
            repo = PassengerRepository(session)
            passengers = await repo.list_by_user_id(user_id)
            return [PassengerRead.model_validate(p) for p in passengers]

    async def get_or_create_user(
        self, external_user_id: str, display_name: str | None = None
    ) -> uuid.UUID:
        """Fetch user by external chat ID or register a new user entity."""
        async with self.db_manager.session() as session:
            repo = UserRepository(session)
            user, _ = await repo.get_or_create(external_user_id, display_name)
            return user.id

    async def add_passenger(
        self, user_id: uuid.UUID, name: str, age: int, gender: str
    ) -> PassengerRead:
        """Create and persist a new passenger under the given user."""
        async with self.db_manager.session() as session:
            repo = PassengerRepository(session)
            passenger = Passenger(
                user_id=user_id,
                name=name.strip(),
                age=age,
                gender=gender.strip().upper(),
            )
            created = await repo.add(passenger)
            logger.info("Added passenger %s for user %s", created.id, user_id)
            return PassengerRead.model_validate(created)

    async def validate_passenger_ownership(
        self, user_id: uuid.UUID, passenger_ids: Sequence[uuid.UUID]
    ) -> list[Passenger]:
        """Verify that all passenger IDs exist and are owned by user_id."""
        if not passenger_ids:
            return []

        async with self.db_manager.session() as session:
            repo = PassengerRepository(session)
            passengers = await repo.get_by_ids_and_user(list(passenger_ids), user_id)
            found_ids = {p.id for p in passengers}

            for pid in passenger_ids:
                if pid not in found_ids:
                    raise UnauthorizedResourceError(
                        f"Passenger '{pid}' does not exist or does not belong to user '{user_id}'.",
                        details={"passenger_id": str(pid), "user_id": str(user_id)},
                    )

            return list(passengers)
