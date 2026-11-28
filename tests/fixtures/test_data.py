"""Reusable test data fixtures."""

from datetime import date

SAMPLE_USER_DATA = {
    "external_user_id": "telegram_user_987654",
    "display_name": "Arjun Sharma",
}

SAMPLE_PASSENGER_DATA = {
    "name": "Arjun Sharma",
    "age": 32,
    "gender": "M",
}

SAMPLE_BOOKING_DATA = {
    "journey_date": date(2026, 12, 15),
    "source": "NDLS",
    "destination": "MMCT",
    "travel_class": "2A",
    "quota": "GN",
}
