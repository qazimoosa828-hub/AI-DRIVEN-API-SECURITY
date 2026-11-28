"""API2:2023 — Broken Authentication Checker."""

import hashlib
from typing import Any, Optional
import httpx

from app.security.base import BaseSecurityCheck, SecurityCheckResult


class AuthenticationChecker(BaseSecurityCheck):
    """Checks for missing authentication, weak token validation, and unauthenticated access."""

    category = "API2:2023"
    name = "Broken Authentication"
    description = "Checks endpoints that declare or require authentication to see if they can be accessed without tokens or with invalid tokens."
    severity = "high"

    async def execute(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        endpoint: dict[str, Any],
        auth_headers: Optional[dict[str, str]] = None,
        secondary_auth_headers: Optional[dict[str, str]] = None,
        extra_config: Optional[dict[str, Any]] = None,
    ) -> list[SecurityCheckResult]:
        results: list[SecurityCheckResult] = []
        clean_base = str(base_url).strip().rstrip("/")
        path = endpoint.get("path", "")
        if not path.startswith("/"):
            path = "/" + path
        method = endpoint.get("method", "GET").upper()
        auth_required = endpoint.get("authentication_required", False)

        # Normalize path for testing
        import re
        sample_id = "101" if "order" in path.lower() else "alice" if "user" in path.lower() else "1"
        test_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", sample_id, path)
        target_url = f"{clean_base}{test_path}"

        # Skip login and register endpoints from missing auth check
        if any(kw in path.lower() for kw in ["/login", "/register", "/signup", "/token", "/auth/login"]):
            return results

        try:
            # 1. Missing Token Test: Send request with zero authentication headers
            resp_no_auth = await client.request(
                method,
                target_url,
                headers={},
                timeout=10.0,
            )

            # If the endpoint documentation states auth is required, or it contains sensitive keywords (/user, /items, /account, /profile, /orders, /admin)
            sensitive_keywords = ["user", "item", "account", "profile", "order", "admin", "dashboard", "secret", "private"]
            is_sensitive = any(kw in path.lower() for kw in sensitive_keywords)

            if (auth_required or is_sensitive) and resp_no_auth.status_code == 200:
                results.append(
                    SecurityCheckResult(
                        category=self.category,
                        name=f"Missing Authentication on Sensitive Endpoint {path}",
                        vulnerable=True,
                        severity="high",
                        confidence_score=0.85,
                        risk_score=8.5,
                        verification_status="confirmed",
                        description=f"Endpoint {method} {path} handled sensitive operations or resources but responded with HTTP 200 without requiring any authentication credentials.",
                        evidence_summary=(
                            f"Target: {method} {target_url}\n"
                            f"Headers Sent: None\n"
                            f"HTTP Status: {resp_no_auth.status_code}\n"
                            f"Response Snippet: {resp_no_auth.text[:120]}"
                        ),
                        impact="Anonymous external actors can access protected resources and functions without authentication.",
                        remediation="Ensure mandatory authentication middleware is applied to all sensitive API routes. Return HTTP 401 Unauthorized when credentials are absent.",
                        request_metadata={"url": target_url, "method": method, "headers": {}},
                        response_metadata={"status_code": resp_no_auth.status_code, "headers": dict(resp_no_auth.headers)},
                        response_hash=hashlib.sha256(resp_no_auth.content).hexdigest(),
                        endpoint_path=path,
                        endpoint_method=method,
                    )
                )

            # 2. Invalid Token Test: Send fake/malformed token
            invalid_headers = {"Authorization": "Bearer invalid_malformed_token_123456789"}
            resp_bad_token = await client.request(
                method,
                target_url,
                headers=invalid_headers,
                timeout=10.0,
            )

            if (auth_required or is_sensitive) and resp_bad_token.status_code == 200:
                results.append(
                    SecurityCheckResult(
                        category=self.category,
                        name=f"Invalid Token Accepted on {path}",
                        vulnerable=True,
                        severity="critical",
                        confidence_score=0.9,
                        risk_score=9.0,
                        verification_status="confirmed",
                        description=f"Endpoint {method} {path} returned HTTP 200 OK when presented with a fabricated, invalid JWT bearer token.",
                        evidence_summary=(
                            f"Target: {method} {target_url}\n"
                            f"Authorization: Bearer invalid_malformed_token_123456789\n"
                            f"HTTP Status: {resp_bad_token.status_code}\n"
                            f"Response Snippet: {resp_bad_token.text[:120]}"
                        ),
                        impact="Attackers can bypass authentication completely by supplying arbitrary token strings.",
                        remediation="Strictly validate token signatures, expiration times, and cryptographic integrity before processing requests. Reject malformed tokens with HTTP 401.",
                        request_metadata={"url": target_url, "method": method, "headers": invalid_headers},
                        response_metadata={"status_code": resp_bad_token.status_code},
                        response_hash=hashlib.sha256(resp_bad_token.content).hexdigest(),
                        endpoint_path=path,
                        endpoint_method=method,
                    )
                )

        except (httpx.InvalidURL, httpx.RequestError) as net_err:
            raise net_err
        except Exception:
            pass

        return results
