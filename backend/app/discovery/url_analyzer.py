"""URL analyzer for API endpoint discovery from base URLs."""

from urllib.parse import urlparse
from typing import Any


class URLAnalyzer:
    """Analyzes URLs to extract API endpoint patterns."""

    COMMON_API_PATHS = [
        "/api",
        "/api/v1",
        "/api/v2",
        "/health",
        "/status",
        "/docs",
        "/openapi.json",
        "/swagger.json",
        "/redoc",
    ]

    def __init__(self, base_url: str):
        """Initialize with the target base URL.

        Args:
            base_url: Base URL of the API to analyze.
        """
        self.base_url = base_url.rstrip("/")
        self.parsed = urlparse(self.base_url)

    def validate_url(self) -> bool:
        """Validate the base URL format."""
        return bool(self.parsed.scheme and self.parsed.netloc)

    def get_host(self) -> str:
        """Extract the hostname from the base URL."""
        return self.parsed.netloc

    def get_scheme(self) -> str:
        """Extract the scheme (http/https) from the base URL."""
        return self.parsed.scheme

    def get_common_discovery_urls(self) -> list[str]:
        """Generate a list of common API discovery URLs to probe.

        Returns:
            List of URLs to check for API specifications.
        """
        urls = []
        for path in self.COMMON_API_PATHS:
            urls.append(f"{self.base_url}{path}")
        return urls

    def normalize_endpoint_path(self, path: str) -> str:
        """Normalize an endpoint path.

        Args:
            path: Raw endpoint path.

        Returns:
            Normalized path string.
        """
        if not path.startswith("/"):
            path = "/" + path
        return path.rstrip("/") or "/"

    def build_full_url(self, path: str) -> str:
        """Build a full URL from a path.

        Args:
            path: Endpoint path.

        Returns:
            Full URL string.
        """
        normalized = self.normalize_endpoint_path(path)
        return f"{self.base_url}{normalized}"

    def extract_path_parameters(self, path: str) -> list[dict[str, Any]]:
        """Extract path parameters from a URL template.

        Args:
            path: URL path with parameter placeholders like {id}.

        Returns:
            List of parameter dicts.
        """
        params = []
        parts = path.split("/")
        for part in parts:
            if part.startswith("{") and part.endswith("}"):
                param_name = part[1:-1]
                params.append({
                    "name": param_name,
                    "in": "path",
                    "required": True,
                    "type": "string",
                })
        return params
