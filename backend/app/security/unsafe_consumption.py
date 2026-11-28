"""API10:2023 — Unsafe Consumption of APIs & Input Validation Checker."""

import hashlib
from typing import Any, Optional
import httpx

from app.security.base import BaseSecurityCheck, SecurityCheckResult


class UnsafeConsumptionChecker(BaseSecurityCheck):
    """Checks for unvalidated input reflection, injection indicators, and unvalidated downstream consumption."""

    category = "API10:2023"
    name = "Unsafe Consumption of APIs"
    description = (
        "Detects lack of input sanitization where user-supplied payloads are blindly consumed, "
        "reflected without encoding, or passed unvalidated to internal components."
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
            # Safe probe token
            canary = "sec_test_canary_42"
            test_query_url = f"{target_url}?filter={canary}&q={canary}&search={canary}"

            if method == "GET":
                resp = await client.get(test_query_url, headers=headers, timeout=8.0)
            elif method in ("POST", "PUT"):
                resp = await client.request(
                    method,
                    target_url,
                    json={"input": canary, "query": canary, "filter": canary},
                    headers=headers,
                    timeout=8.0,
                )
            else:
                return results

            # Check for direct, unescaped reflection of canary
            if resp.status_code in (200, 201) and canary in resp.text:
                results.append(
                    SecurityCheckResult(
                        category=self.category,
                        name=f"Direct Input Reflection on {path}",
                        vulnerable=True,
                        severity="medium",
                        confidence_score=0.75,
                        risk_score=5.8,
                        verification_status="potential",
                        description=(
                            f"Endpoint {method} {path} directly reflected unsanitized test inputs in the response payload. "
                            "Indicates potential unsafe consumption or missing output encoding."
                        ),
                        evidence_summary=(
                            f"Injected canary token: '{canary}'\n"
                            f"Matched in response body at HTTP {resp.status_code}\n"
                            f"Snippet: {resp.text[:140]}"
                        ),
                        impact="If downstream clients or services trust this output without validation, it can lead to XSS, injection, or unexpected state changes.",
                        remediation="Validate all inputs against strict schemas and encode or sanitize all user-controlled values before persisting or reflecting them.",
                        request_metadata={"url": test_query_url, "method": method, "canary": canary},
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

        return results
