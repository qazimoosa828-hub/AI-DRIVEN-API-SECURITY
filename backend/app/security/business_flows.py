"""API6:2023 — Unrestricted Access to Sensitive Business Flows Checker."""

import hashlib
from typing import Any, Optional
import httpx

from app.security.base import BaseSecurityCheck, SecurityCheckResult


class BusinessFlowsChecker(BaseSecurityCheck):
    """Checks for automated abuse vulnerabilities on business-critical flows (checkout, promo, booking, order)."""

    category = "API6:2023"
    name = "Unrestricted Access to Sensitive Business Flows"
    description = (
        "Identifies business-critical flows (order creation, coupons, registrations) "
        "and tests whether they can be executed repeatedly in rapid succession without rate limits or anti-automation controls."
    )
    severity = "medium"

    BUSINESS_KEYWORDS = ["/order", "/checkout", "/buy", "/promo", "/coupon", "/voucher", "/transfer", "/booking", "/reserve", "/cart"]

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

        if method not in ("POST", "PUT", "PATCH"):
            return results

        is_business_flow = any(kw in path.lower() for kw in self.BUSINESS_KEYWORDS)
        if not is_business_flow:
            return results

        import re
        sample_id = "101" if "order" in path.lower() else "alice" if "user" in path.lower() else "1"
        test_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", sample_id, path)
        target_url = f"{clean_base}{test_path}"
        headers = auth_headers or {}

        try:
            # Low-volume burst test (3 safe, non-destructive requests)
            # Safe dummy payload
            payload = {"product": "TestWidget", "quantity": 1, "code": "DEMO2024"}

            responses = []
            for _ in range(3):
                r = await client.request(method, target_url, json=payload, headers=headers, timeout=5.0)
                responses.append(r.status_code)

            # If all 3 rapid requests return 200/201 with zero throttling (429) or anti-abuse response
            if all(sc in (200, 201) for sc in responses):
                results.append(
                    SecurityCheckResult(
                        category=self.category,
                        name=f"Potential Business Flow Automation on {path}",
                        vulnerable=True,
                        severity="medium",
                        confidence_score=0.7,
                        risk_score=6.5,
                        verification_status="potential",
                        description=(
                            f"Sensitive business transaction endpoint {method} {path} processed multiple rapid requests "
                            "without rate limiting, CAPTCHA, or velocity-checking mechanisms."
                        ),
                        evidence_summary=(
                            f"Target: {method} {target_url}\n"
                            f"Rapid 3-request probe response codes: {responses}\n"
                            f"Zero rate-limiting or velocity controls observed."
                        ),
                        impact="Malicious bots can execute automated bulk purchases, scrape inventory, or rapidly exhaust promotional vouchers.",
                        remediation="Implement transaction velocity limits, bot protection heuristics, and strict per-user request throttling on business-critical flows.",
                        request_metadata={"url": target_url, "method": method, "burst_count": 3},
                        response_metadata={"response_codes": responses},
                        response_hash=hashlib.sha256(str(responses).encode()).hexdigest(),
                        endpoint_path=path,
                        endpoint_method=method,
                    )
                )

        except (httpx.InvalidURL, httpx.RequestError) as net_err:
            raise net_err
        except Exception:
            pass

        return results
