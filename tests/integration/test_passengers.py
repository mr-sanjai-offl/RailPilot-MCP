"""Integration tests verifying strict user passenger scoping and isolation."""

import pytest

from railpilot.database.session import DatabaseManager
from railpilot.exceptions import UnauthorizedResourceError
from railpilot.services.passenger import PassengerService


@pytest.mark.asyncio
async def test_passenger_user_isolation(test_db_manager: DatabaseManager) -> None:
    """Verify that User A can never view or select User B's passengers."""
    service = PassengerService(test_db_manager)

    # 1. Register User A and create passenger
    user_a_id = await service.get_or_create_user("user_a_ext", "User Alpha")
    p_a = await service.add_passenger(user_a_id, "Passenger Alpha", 30, "M")

    # 2. Register User B and create passenger
    user_b_id = await service.get_or_create_user("user_b_ext", "User Beta")
    p_b = await service.add_passenger(user_b_id, "Passenger Beta", 25, "F")

    # 3. User A queries own passengers -> should only see Passenger Alpha
    passengers_a = await service.get_passengers_for_user(user_a_id)
    assert len(passengers_a) == 1
    assert passengers_a[0].id == p_a.id
    assert passengers_a[0].name == "Passenger Alpha"

    # 4. User B queries own passengers -> should only see Passenger Beta
    passengers_b = await service.get_passengers_for_user(user_b_id)
    assert len(passengers_b) == 1
    assert passengers_b[0].id == p_b.id
    assert passengers_b[0].name == "Passenger Beta"

    # 5. User A tries to validate ownership of User B's passenger -> must raise UnauthorizedResourceError
    with pytest.raises(UnauthorizedResourceError) as exc:
        await service.validate_passenger_ownership(user_a_id, [p_b.id])
    assert "does not belong to user" in str(exc.value)
