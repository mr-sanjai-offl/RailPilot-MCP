"""Booking repository for managing booking records and statuses."""

import uuid
from collections.abc import Sequence
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.booking.state_machine import BookingStateMachine
from railpilot.database.models.booking import Booking, BookingStatus
from railpilot.database.models.booking_state import BookingState
from railpilot.database.repositories.base import BaseRepository
from railpilot.exceptions import BookingNotFoundError
from railpilot.schemas.enums import BookingWorkflowState

TERMINAL_STATES = {
    BookingWorkflowState.COMPLETED,
    BookingWorkflowState.CANCELLED,
}


class BookingRepository(BaseRepository[Booking]):
    """Repository managing train bookings with strict user ownership scoping."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Booking, session)

    async def get_by_id_and_user(self, booking_id: uuid.UUID, user_id: uuid.UUID) -> Booking | None:
        """Fetch booking by primary key ensuring it belongs to the given user."""
        stmt = select(Booking).where(Booking.id == booking_id, Booking.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_active_booking(self, user_id: uuid.UUID) -> Booking | None:
        """Fetch the most recent active (non-terminal) booking for the user."""
        stmt = (
            select(Booking)
            .where(
                Booking.user_id == user_id,
                Booking.workflow_state.not_in([s.value for s in TERMINAL_STATES]),
            )
            .order_by(Booking.updated_at.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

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

    async def create_booking(
        self,
        user_id: uuid.UUID,
        source: str,
        destination: str,
        journey_date: date,
        travel_class: str,
        quota: str = "GENERAL",
        train_number: str | None = None,
        train_name: str | None = None,
        fare: float | None = None,
        initial_state: BookingWorkflowState = BookingWorkflowState.IDLE,
    ) -> Booking:
        """Create a new booking and persist initial state entry."""
        booking = Booking(
            user_id=user_id,
            source=source,
            destination=destination,
            journey_date=journey_date,
            travel_class=travel_class,
            quota=quota,
            train_number=train_number,
            train_name=train_name,
            fare=fare,
            workflow_state=initial_state,
            status=BookingStatus.DRAFT,
            passenger_ids=[],
        )
        created = await self.add(booking)

        # Record initial state audit entry
        state_entry = BookingState(
            booking_id=created.id,
            state=initial_state.value,
            context={
                "source": source,
                "destination": destination,
                "journey_date": str(journey_date),
                "travel_class": travel_class,
                "quota": quota,
            },
        )
        self.session.add(state_entry)
        await self.session.flush()

        return created

    async def update_workflow_state(
        self,
        booking_id: uuid.UUID,
        user_id: uuid.UUID,
        target_state: BookingWorkflowState,
        context_data: dict[str, Any] | None = None,
    ) -> Booking:
        """Transition workflow state using state machine and log an audit state record."""
        booking = await self.get_by_id_and_user(booking_id, user_id)
        if not booking:
            raise BookingNotFoundError(
                f"Booking '{booking_id}' not found for user '{user_id}'.",
                details={"booking_id": str(booking_id), "user_id": str(user_id)},
            )

        # Verify state machine transition
        new_state = BookingStateMachine.transition(booking.workflow_state, target_state)
        booking.workflow_state = new_state

        # Map to high-level BookingStatus if applicable
        if new_state == BookingWorkflowState.REVIEW:
            booking.status = BookingStatus.READY
        elif new_state == BookingWorkflowState.USER_CONFIRMED:
            booking.status = BookingStatus.USER_CONFIRMED
        elif new_state == BookingWorkflowState.BOOKING_HANDOFF:
            booking.status = BookingStatus.HANDED_OFF
        elif new_state == BookingWorkflowState.COMPLETED:
            booking.status = BookingStatus.COMPLETED
        elif new_state == BookingWorkflowState.FAILED:
            booking.status = BookingStatus.FAILED
        elif new_state == BookingWorkflowState.CANCELLED:
            booking.status = BookingStatus.CANCELLED

        # Log state transition audit
        state_entry = BookingState(
            booking_id=booking.id,
            state=new_state.value,
            context=context_data or {},
        )
        self.session.add(state_entry)
        await self.session.flush()
        await self.session.refresh(booking)

        return booking

    async def update_train_selection(
        self,
        booking_id: uuid.UUID,
        user_id: uuid.UUID,
        train_number: str,
        train_name: str,
        fare: float | None = None,
    ) -> Booking:
        """Update selected train and advance state to TRAIN_SELECTED."""
        booking = await self.get_by_id_and_user(booking_id, user_id)
        if not booking:
            raise BookingNotFoundError(f"Booking '{booking_id}' not found for user '{user_id}'.")

        booking.train_number = train_number
        booking.train_name = train_name
        if fare is not None:
            booking.fare = fare

        # Transition state to TRAIN_SELECTED if currently SEARCHING or DETAILS_COMPLETE
        if booking.workflow_state in (
            BookingWorkflowState.SEARCHING,
            BookingWorkflowState.DETAILS_COMPLETE,
            BookingWorkflowState.COLLECTING_DETAILS,
        ):
            booking.workflow_state = BookingWorkflowState.TRAIN_SELECTED

        state_entry = BookingState(
            booking_id=booking.id,
            state=booking.workflow_state.value,
            context={
                "action": "train_selected",
                "train_number": train_number,
                "train_name": train_name,
                "fare": fare,
            },
        )
        self.session.add(state_entry)
        await self.session.flush()
        await self.session.refresh(booking)
        return booking

    async def update_passengers(
        self,
        booking_id: uuid.UUID,
        user_id: uuid.UUID,
        passenger_ids: list[str],
    ) -> Booking:
        """Assign passenger IDs to booking and advance state to PASSENGERS_READY."""
        booking = await self.get_by_id_and_user(booking_id, user_id)
        if not booking:
            raise BookingNotFoundError(f"Booking '{booking_id}' not found for user '{user_id}'.")

        booking.passenger_ids = passenger_ids

        if booking.workflow_state in (
            BookingWorkflowState.TRAIN_SELECTED,
            BookingWorkflowState.PASSENGERS_READY,
        ):
            booking.workflow_state = BookingWorkflowState.PASSENGERS_READY

        state_entry = BookingState(
            booking_id=booking.id,
            state=booking.workflow_state.value,
            context={"action": "passengers_assigned", "count": len(passenger_ids)},
        )
        self.session.add(state_entry)
        await self.session.flush()
        await self.session.refresh(booking)
        return booking
