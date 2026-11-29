"""Unit tests for browser session security: token generation, hashing, and verification."""

from railpilot.browser.security import (
    generate_handoff_token,
    hash_handoff_token,
    verify_handoff_token,
)


def test_token_generation_entropy_and_format():
    """Verify generated tokens are cryptographically strong and unique."""
    tokens = {generate_handoff_token() for _ in range(100)}
    # 100 uniquely generated tokens
    assert len(tokens) == 100

    token = generate_handoff_token()
    # urlsafe_b64 of 32 bytes produces a 43-character base64 string
    assert len(token) >= 40
    # URL-safe characters only
    assert all(c.isalnum() or c in ("-", "_") for c in token)


def test_token_hashing_sha256():
    """Verify SHA-256 hashing is deterministic and 64 hex characters."""
    token = "test_token_sample_12345"
    hash1 = hash_handoff_token(token)
    hash2 = hash_handoff_token(token)

    assert hash1 == hash2
    assert len(hash1) == 64
    # Hex string
    assert all(c in "0123456789abcdef" for c in hash1)


def test_timing_safe_token_verification():
    """Verify timing-safe verification correctly validates tokens against stored hashes."""
    token = generate_handoff_token()
    token_hash = hash_handoff_token(token)

    # Valid token against its hash
    assert verify_handoff_token(token, token_hash) is True

    # Invalid token against hash
    assert verify_handoff_token("wrong_token_value", token_hash) is False

    # Empty token against hash
    assert verify_handoff_token("", token_hash) is False

    # Valid token against wrong hash
    wrong_hash = hash_handoff_token(generate_handoff_token())
    assert verify_handoff_token(token, wrong_hash) is False
