"""Authentication and principal models for RailPilot MCP."""

from dataclasses import dataclass, field
from uuid import UUID


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    """Represents a verified security principal within the request context."""

    user_id: UUID
    roles: tuple[str, ...] = ("user",)
    scopes: tuple[str, ...] = ("booking:*", "memory:*", "scheduler:*", "browser:*")
    is_authenticated: bool = True
    metadata: dict[str, str] = field(default_factory=dict)

    def has_role(self, role: str) -> bool:
        """Check if the principal possesses a specific role."""
        return role in self.roles or "admin" in self.roles

    def has_scope(self, scope: str) -> bool:
        """Check if the principal is granted a specific scope (supports wildcards)."""
        if "*:*" in self.scopes or "*" in self.scopes:
            return True
        if scope in self.scopes:
            return True
        category, _, _ = scope.partition(":")
        return f"{category}:*" in self.scopes
