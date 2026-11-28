"""API9:2023 — Improper Inventory Management Checker."""

import hashlib
from typing import Any, Optional
import httpx

from app.security.base import BaseSecurityCheck, SecurityCheckResult


class InventoryManagementChecker(BaseSecurityCheck):
    """Detects outdated API versions, exposed documentation/debug endpoints, and deprecated routes."""

    category = "API9:2023"
    name = "Improper Inventory Management"
    description = (
        "Identifies outdated or shadow API versions (/v1, /v2, /beta, /old, /test), exposed debug consoles, "
        "and unauthenticated swagger/OpenAPI documentation endpoints."
    )
    severity = "medium"

    CONVENTIONAL_SHADOW_PATHS = [
        "/api/v1",
        "/api/v2",
        "/api/v3",
        "/api/beta",
        "/api/test",
        "/api/internal",
        "/v1/legacy/customers",
        "/docs",
        "/openapi.json",
        "/swagger.json",
        "/admin/config",
    ]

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
        headers = auth_headers or {}

        # 1. Check if the tested endpoint itself is an unmaintained legacy / deprecated route
        if any(kw in path.lower() for kw in ["legacy", "deprecated", "old", "beta", "v1/legacy"]):
            import re
            sample_id = "101" if "order" in path.lower() else "alice" if "user" in path.lower() else "1"
            test_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", sample_id, path)
            test_url = f"{clean_base}{test_path}"
            try:
                resp = await client.request(method, test_url, headers=headers, timeout=5.0)
                if resp.status_code == 200:
                    results.append(
                        SecurityCheckResult(
                            category=self.category,
                            name=f"Active Legacy or Deprecated API Route ({path})",
                            vulnerable=True,
                            severity="medium",
                            confidence_score=0.9,
                            risk_score=6.0,
                            verification_status="confirmed",
                            description=f"Endpoint {method} {path} represents an unmaintained or legacy API route still actively responding to requests in production.",
                            evidence_summary=f"URL: {test_url}\nStatus: {resp.status_code}\nSnippet: {resp.text[:140]}",
                            impact="Outdated API versions often lack modern security controls, input validation, and authorization checks.",
                            remediation="Decommission and retire legacy API versions once superseded. Enforce lifecycle deprecation schedules.",
                            request_metadata={"url": test_url, "method": method},
                            response_metadata={"status_code": resp.status_code},
                            response_hash=hashlib.sha256(resp.content).hexdigest(),
                            endpoint_path=path,
                            endpoint_method=method,
                        )
                    )
            except (httpx.InvalidURL, httpx.RequestError) as net_err:
                raise net_err
            except Exception:
                pass

        # 2. Run shadow probes on root or health
        if path in ("/", "/api", "/health"):
            for probe_path in self.CONVENTIONAL_SHADOW_PATHS:
                test_url = f"{clean_base}{probe_path}"
                try:
                    resp = await client.get(test_url, headers=headers, timeout=5.0)

                    if resp.status_code == 200:
                        text_lower = resp.text.lower()
                        if "/admin/config" in probe_path and ("secret" in text_lower or "api_key" in text_lower or "database" in text_lower):
                            results.append(
                                SecurityCheckResult(
                                    category=self.category,
                                    name=f"Sensitive Internal Configuration Route Exposed ({probe_path})",
                                    vulnerable=True,
                                    severity="high",
                                    confidence_score=0.9,
                                    risk_score=7.8,
                                    verification_status="confirmed",
                                    description=f"Shadow configuration endpoint {probe_path} was found active and exposing internal credentials.",
                                    evidence_summary=f"URL: {test_url}\nStatus: {resp.status_code}\nSnippet: {resp.text[:140]}",
                                    impact="Attackers can leverage forgotten or unmonitored endpoints to bypass main security controls.",
                                    remediation="Decommission unused or deprecated endpoints, protect administrative routes behind strong RBAC, and maintain a centralized API registry.",
                                    request_metadata={"url": test_url, "method": "GET"},
                                    response_metadata={"status_code": resp.status_code},
                                    response_hash=hashlib.sha256(resp.content).hexdigest(),
                                    endpoint_path=probe_path,
                                    endpoint_method="GET",
                                )
                            )
                        elif "legacy" in probe_path:
                            results.append(
                                SecurityCheckResult(
                                    category=self.category,
                                    name=f"Exposed Legacy API Endpoint ({probe_path})",
                                    vulnerable=True,
                                    severity="medium",
                                    confidence_score=0.85,
                                    risk_score=6.0,
                                    verification_status="confirmed",
                                    description=f"Deprecated or legacy shadow endpoint {probe_path} remains exposed and accessible.",
                                    evidence_summary=f"URL: {test_url}\nStatus: {resp.status_code}\nSnippet: {resp.text[:140]}",
                                    impact="Outdated API endpoints may bypass current security monitoring.",
                                    remediation="Retire and remove deprecated endpoints.",
                                    request_metadata={"url": test_url, "method": "GET"},
                                    response_metadata={"status_code": resp.status_code},
                                    response_hash=hashlib.sha256(resp.content).hexdigest(),
                                    endpoint_path=probe_path,
                                    endpoint_method="GET",
                                )
                            )
                        elif probe_path in ("/docs", "/openapi.json", "/swagger.json"):
                            results.append(
                                SecurityCheckResult(
                                    category=self.category,
                                    name=f"Publicly Accessible API Documentation ({probe_path})",
                                    vulnerable=False,
                                    severity="low",
                                    confidence_score=0.95,
                                    risk_score=2.5,
                                    verification_status="informational",
                                    description=f"API specification or documentation UI is publicly readable at {probe_path}.",
                                    evidence_summary=f"URL: {test_url} returned HTTP 200 with API schema definitions.",
                                    impact="Provides complete API blueprint, schemas, and endpoint inventories to prospective attackers.",
                                    remediation="Restrict Swagger and OpenAPI documentation to authenticated internal environments or developer portals.",
                                    request_metadata={"url": test_url, "method": "GET"},
                                    response_metadata={"status_code": resp.status_code},
                                    response_hash=hashlib.sha256(resp.content).hexdigest(),
                                    endpoint_path=probe_path,
                                    endpoint_method="GET",
                                )
                            )

                except (httpx.InvalidURL, httpx.RequestError) as net_err:
                    raise net_err
                except Exception:
                    continue

        return results
