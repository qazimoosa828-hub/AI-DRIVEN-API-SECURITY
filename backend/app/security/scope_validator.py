"""Scope enforcement, URL validation, and SSRF prevention."""

import ipaddress
import socket
from urllib.parse import urlparse
from app.core.exceptions import BadRequestError, ForbiddenError
from app.core.url_utils import sanitize_url


class ScopeValidator:
    """Validates targets to ensure testing is strictly within authorized scope

    and protects against SSRF vulnerabilities during scanning.
    """

    ALLOWED_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0"}

    @classmethod
    def validate_target_url(
        cls,
        url: str,
        approved_hosts: list[str] | None = None,
        allow_localhost: bool = True,
    ) -> str:
        """Validate that a target URL is properly formatted, authorized, and safe.

        Args:
            url: The URL to validate.
            approved_hosts: List of user-authorized hostnames or IP addresses.
            allow_localhost: Whether localhost targets are permitted (demo mode).

        Returns:
            Normalized URL string.

        Raises:
            BadRequestError: If URL is malformed or uses unsupported schemes.
            ForbiddenError: If target is out of approved scope or targets restricted ranges.
        """
        if not url:
            raise BadRequestError("Target URL cannot be empty")

        url = sanitize_url(url)
        parsed = urlparse(url)
        if not parsed.scheme or parsed.scheme not in ("http", "https"):
            raise BadRequestError(f"Unsupported URL scheme '{parsed.scheme}'. Only HTTP and HTTPS are permitted.")

        host = parsed.hostname
        if not host:
            raise BadRequestError("Invalid URL: missing hostname")

        # Normalize host
        host_lower = host.lower()

        # Check localhost demo mode
        is_localhost = host_lower in cls.ALLOWED_LOCAL_HOSTS or host_lower.endswith(".local") or host_lower.endswith(".localhost")

        if is_localhost and not allow_localhost:
            raise ForbiddenError("Localhost scanning is disabled in this environment.")

        # If not localhost, enforce remote safety (SSRF defense against private networks)
        if not is_localhost:
            try:
                # Resolve DNS to verify actual IP
                addr_info = socket.getaddrinfo(host, None)
                for item in addr_info:
                    ip_str = item[4][0]
                    ip = ipaddress.ip_address(ip_str)
                    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                        raise ForbiddenError(
                            f"Target host '{host}' resolves to restricted IP range ({ip_str}). Remote scans cannot target private networks."
                        )
            except socket.gaierror:
                raise BadRequestError(f"Unable to resolve host: {host}")

        # Check against approved hosts if specified
        if approved_hosts:
            normalized_approved = [h.lower() for h in approved_hosts]
            # Match hostname or hostname with port
            target_netloc = parsed.netloc.lower()
            if host_lower not in normalized_approved and target_netloc not in normalized_approved:
                raise ForbiddenError(f"Host '{parsed.netloc}' is not in the approved target scope.")

        return url.rstrip("/")
