"""Cryptographic security utilities for browser session handoff tokens."""

import hashlib
import hmac
import secrets


def generate_handoff_token(nbytes: int = 32) -> str:
    """Generate a cryptographically secure URL-safe random handoff token.

    The raw token is returned only once to the initiating user and never persisted or logged.
    """
    return secrets.token_urlsafe(nbytes)


def hash_handoff_token(token: str) -> str:
    """Compute the SHA-256 hexadecimal digest of the raw handoff token for persistent storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_handoff_token(token: str, expected_hash: str) -> bool:
    """Perform constant-time comparison to verify a presented token against stored hash."""
    computed_hash = hash_handoff_token(token)
    return hmac.compare_digest(computed_hash, expected_hash)
