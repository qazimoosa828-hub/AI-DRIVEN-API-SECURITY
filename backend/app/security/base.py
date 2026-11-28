"""Base class and data models for security assessment modules."""

from abc import ABC, abstractmethod
from typing import Optional, Any
from pydantic import BaseModel, Field
import httpx


class SecurityCheckResult(BaseModel):
    """Result of a security check execution."""
    category: str
    name: str
    vulnerable: bool
    severity: str = "medium"  # critical, high, medium, low, informational
    confidence_score: float = Field(default=0.5, ge=0.0, le=1.0)
    risk_score: float = Field(default=0.0, ge=0.0, le=10.0)
    verification_status: str = "potential"  # confirmed, potential, informational, inconclusive
    description: str = ""
    evidence_summary: str = ""
    impact: str = ""
    remediation: str = ""
    request_metadata: dict[str, Any] = Field(default_factory=dict)
    response_metadata: dict[str, Any] = Field(default_factory=dict)
    response_hash: Optional[str] = None
    endpoint_path: Optional[str] = None
    endpoint_method: Optional[str] = None


class BaseSecurityCheck(ABC):
    """Abstract base class for all OWASP API Security assessment checks."""

    category: str = "API"
    name: str = "Base Security Check"
    description: str = ""
    severity: str = "medium"

    @abstractmethod
    async def execute(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        endpoint: dict[str, Any],
        auth_headers: Optional[dict[str, str]] = None,
        secondary_auth_headers: Optional[dict[str, str]] = None,
        extra_config: Optional[dict[str, Any]] = None,
    ) -> list[SecurityCheckResult]:
        """Execute the security check against an endpoint.

        Args:
            client: HTTPX async client.
            base_url: Base URL of the API.
            endpoint: Dict containing endpoint metadata (path, method, parameters, schemas).
            auth_headers: Primary authorization headers (e.g., test user 1).
            secondary_auth_headers: Secondary authorization headers (e.g., test user 2 for BOLA).
            extra_config: Additional scan configuration.

        Returns:
            List of SecurityCheckResult instances.
        """
        pass
