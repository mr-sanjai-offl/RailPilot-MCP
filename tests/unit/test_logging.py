"""Unit tests for structured logging and secret redaction."""

import logging

from railpilot.logging import SecretRedactionFilter


def test_secret_redaction_filter() -> None:
    filter_instance = SecretRedactionFilter()

    # Mask password
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="",
        lineno=0,
        msg='Connecting with password="super_secret_password" to DB',
        args=(),
        exc_info=None,
    )
    filter_instance.filter(record)
    assert "super_secret_password" not in record.msg
    assert "[REDACTED]" in record.msg

    # Mask token
    record2 = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="",
        lineno=0,
        msg="Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.xyz",
        args=(),
        exc_info=None,
    )
    filter_instance.filter(record2)
    assert "eyJhbGci" not in record2.msg
    assert "[REDACTED]" in record2.msg
