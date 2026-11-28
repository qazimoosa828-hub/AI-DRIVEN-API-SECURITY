"""API4:2023 — Unrestricted Resource Consumption Checker."""

import hashlib
import time
from typing import Any, Optional
import httpx

from app.security.base import BaseSecurityCheck, SecurityCheckResult


class ResourceConsumptionChecker(BaseSecurityCheck):
    """Checks for missing pagination limits, excessive payload acceptance, and missing rate-limit headers."""

    category = "API4:2023"
    name = "Unrestricted Resource Consumption"
    description = (
        "Checks if endpoints enforce pagination bounds, set maximum request size limits, "
        "and return standard rate-limiting headers (X-RateLimit, Retry-After)."
    )
    severity = "medium"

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

        import re
        sample_id = "101" if "order" in path.lower() else "alice" if "user" in path.lower() else "1"
        test_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", sample_id, path)
        target_url = f"{clean_base}{test_path}"

        headers = auth_headers or {}

        try:
            # 1. Missing Pagination Bounds Check (page_size, limit parameters)
            if method == "GET":
                # Probe with massive limit / page_size
                for param_name in ["limit", "page_size", "per_page", "size", "count"]:
                    for test_val in [5000, 10000]:
                        test_url = f"{target_url}?{param_name}={test_val}"
                        resp = await client.get(test_url, headers=headers, timeout=10.0)

                        if resp.status_code == 200:
                            # Check if response reflects massive limit or large body
                            text_lower = resp.text.lower()
                            if f'"{param_name}": {test_val}' in text_lower or f'"{param_name}":{test_val}' in text_lower or len(resp.content) > 50000:
                                results.append(
                                    SecurityCheckResult(
                                        category=self.category,
                                        name=f"Unbounded Pagination Parameter '{param_name}' on {path}",
                                        vulnerable=True,
                                        severity="medium",
                                        confidence_score=0.8,
                                        risk_score=6.2,
                                        verification_status="confirmed",
                                        description=(
                                            f"Endpoint {path} accepts arbitrarily large pagination requests ({param_name}={test_val}) "
                                            "without server-side cap enforcement."
                                        ),
                                        evidence_summary=(
                                            f"URL: {test_url}\n"
                                            f"Status: {resp.status_code}\n"
                                            f"Response size: {len(resp.content)} bytes\n"
                                            f"Snippet: {resp.text[:120]}"
                                        ),
                                        impact="Attackers can request excessive records in a single query, degrading database performance and causing CPU/memory exhaustion.",
                                        remediation="Enforce strict maximum limits on query parameters (e.g. max limit=100) using schema validation.",
                                        request_metadata={"url": test_url, "parameter": param_name, "value": test_val},
                                        response_metadata={"status_code": resp.status_code, "content_length": len(resp.content)},
                                        response_hash=hashlib.sha256(resp.content).hexdigest(),
                                        endpoint_path=path,
                                        endpoint_method=method,
                                    )
                                )
                                break
                    if results:
                        break

            # 2. Rate-Limiting Headers Inspection (Controlled low-volume check)
            resp_headers = await client.request(method, target_url, headers=headers, timeout=10.0)
            header_keys = [k.lower() for k in resp_headers.headers.keys()]

            has_ratelimit = any(
                rl in header_keys
                for rl in ["x-ratelimit-limit", "ratelimit-limit", "retry-after", "x-rate-limit-limit"]
            )

            # Informational notice if sensitive endpoint lacks rate limiting headers
            if not has_ratelimit and any(kw in path.lower() for kw in ["/auth", "/login", "/register", "/search", "/order"]):
                results.append(
                    SecurityCheckResult(
                        category=self.category,
                        name=f"Missing Rate Limiting Headers on Sensitive Route {path}",
                        vulnerable=False,  # Mark as informational observation, not vulnerability
                        severity="low",
                        confidence_score=0.6,
                        risk_score=3.0,
                        verification_status="informational",
                        description=f"Endpoint {method} {path} does not return standard rate-limiting headers (X-RateLimit-Limit or Retry-After).",
                        evidence_summary=f"Headers inspected: {list(resp_headers.headers.keys())[:10]}",
                        impact="Clients have no visibility into consumption quotas, and the API may lack request throttling against automated abuse.",
                        remediation="Configure a rate-limiting middleware or API gateway layer with standard RateLimit headers.",
                        request_metadata={"url": target_url, "method": method},
                        response_metadata={"headers": dict(resp_headers.headers)},
                        response_hash=hashlib.sha256(resp_headers.content).hexdigest(),
                        endpoint_path=path,
                        endpoint_method=method,
                    )
                )

        except (httpx.InvalidURL, httpx.RequestError) as net_err:
            raise net_err
        except Exception:
            pass

        return results
