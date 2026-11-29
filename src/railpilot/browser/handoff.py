"""Minimal, privacy-preserving booking context construction for browser handoff."""

from typing import Any

from railpilot.database.models.booking import Booking


def create_browser_handoff_context(booking: Booking) -> dict[str, Any]:
    """Extract a minimal, token-efficient, privacy-safe booking summary for browser handoff.

    Security Rule:
    Strictly NO passwords, OTPs, payment data, cookies, secrets, or full conversation history.
    """
    return {
        "route": {
            "from": booking.source,
            "to": booking.destination,
        },
        "journey_date": str(booking.journey_date),
        "train": {
            "number": booking.train_number or "",
            "name": booking.train_name or "",
        },
        "class": booking.travel_class,
        "quota": booking.quota,
        "passenger_count": len(booking.passenger_ids) if booking.passenger_ids else 0,
    }
