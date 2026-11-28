"""API5:2023 — Broken Function Level Authorization (BFLA) Checker."""

import hashlib
from typing import Any, Optional
import httpx

from app.security.base import BaseSecurityCheck, SecurityCheckResult


class FunctionAuthorizationChecker(BaseSecurityCheck):
    """Checks for access to administrative or privileged functions by non-admin roles."""

    category = "API5:2023"
    name = "Broken Function Level Authorization (BFLA)"
    description = (
        "Determines whether non-privileged user accounts can access administrative, internal, "
        "or high-privilege endpoints (e.g. /admin, /manage, /system, /config)."
    )
    severity = "high"

    ADMIN_PATTERNS = ["/admin", "/superuser", "/manage", "/system", "/root", "/internal", "/config", "/debug"]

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

        is_admin_path = any(p in path.lower() for p in self.ADMIN_PATTERNS)
        if not is_admin_path:
            return results

        import re
        sample_id = "101" if "order" in path.lower() else "alice" if "user" in path.lower() else "1"
        test_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", sample_id, path)
        target_url = f"{clean_base}{test_path}"

        headers = auth_headers or {}

        try:
            # Test access using normal user credentials (auth_headers)
            resp = await client.request(
                method,
                target_url,
                headers=headers,
                timeout=10.0,
            )

            # In BFLA: A regular user token receives HTTP 200 on an admin path
            if resp.status_code == 200:
                results.append(
                    SecurityCheckResult(
                        category=self.category,
                        name=f"Broken Function Level Authorization on {path}",
                        vulnerable=True,
                        severity="high",
                        confidence_score=0.9,
                        risk_score=8.8,
                        verification_status="confirmed",
                        description=(
                            f"Administrative endpoint {method} {path} is accessible with normal user credentials "
                            "without proper role-based authorization enforcement."
                        ),
                        evidence_summary=(
                            f"Target: {method} {target_url}\n"
                            f"Headers Sent: {list(headers.keys())}\n"
                            f"Status Code: {resp.status_code} OK\n"
                            f"Response Snippet: {resp.text[:140]}"
                        ),
                        impact="Regular users can invoke administrative operations, view internal configuration, or modify system settings.",
                        remediation="Enforce Role-Based Access Control (RBAC) middleware verifying that the caller holds an 'admin' role before executing privileged endpoints.",
                        request_metadata={"url": target_url, "method": method},
                        response_metadata={"status_code": resp.status_code, "headers": dict(resp.headers)},
                        response_hash=hashlib.sha256(resp.content).hexdigest(),
                        endpoint_path=path,
                        endpoint_method=method,
                    )
                )
            elif resp.status_code in (401, 403):
                # Endpoint properly protects against regular users
                pass

        except (httpx.InvalidURL, httpx.RequestError) as net_err:
            raise net_err
        except Exception:
            pass

        return results
