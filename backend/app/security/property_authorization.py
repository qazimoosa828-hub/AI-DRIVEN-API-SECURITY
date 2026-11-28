"""API3:2023 — Broken Object Property Level Authorization Checker."""

import hashlib
import json
import re
from typing import Any, Optional
import httpx

from app.security.base import BaseSecurityCheck, SecurityCheckResult


class PropertyAuthorizationChecker(BaseSecurityCheck):
    """Checks for excessive data exposure (sensitive properties in responses)

    and mass assignment (unauthorized property mutation).
    """

    category = "API3:2023"
    name = "Broken Object Property Level Authorization"
    description = (
        "Detects exposure of sensitive internal properties (PII, secrets, internal IDs, password hashes) "
        "and acceptance of unauthorized properties in requests (Mass Assignment)."
    )
    severity = "high"

    SENSITIVE_PROPERTY_PATTERNS = [
        r"password", r"password_hash", r"secret", r"ssn", r"social_security",
        r"credit_card", r"token", r"api_key", r"private_key", r"salt",
        r"internal_notes", r"is_admin", r"role", r"permissions", r"phone", r"address",
        r"internal_cost", r"cost", r"internal"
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

        sample_id = "101" if "order" in path.lower() else "alice" if "user" in path.lower() else "1"
        test_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", sample_id, path)
        target_url = f"{clean_base}{test_path}"

        headers = auth_headers or {}

        try:
            # Check 1: Excessive Data Exposure (Response property analysis)
            if method in ("GET", "POST"):
                resp = await client.request(
                    method,
                    target_url,
                    headers=headers,
                    timeout=10.0,
                )

                if resp.status_code == 200:
                    try:
                        data = resp.json()
                        exposed_keys = self._find_sensitive_keys(data)
                        if exposed_keys:
                            results.append(
                                SecurityCheckResult(
                                    category=self.category,
                                    name=f"Excessive Data Exposure on {path}",
                                    vulnerable=True,
                                    severity="high" if any(k in ["password", "password_hash", "ssn", "secret", "private_key"] for k in exposed_keys) else "medium",
                                    confidence_score=0.85,
                                    risk_score=8.0,
                                    verification_status="confirmed",
                                    description=(
                                        f"Endpoint {method} {path} returned sensitive object properties ({', '.join(exposed_keys)}) "
                                        "that should not be exposed to clients."
                                    ),
                                    evidence_summary=(
                                        f"Sensitive properties detected: {exposed_keys}\n"
                                        f"Response preview: {json.dumps(data)[:200]}..."
                                    ),
                                    impact="Confidential information (PII, secrets, internal privileges) is leaked to clients, aiding reconnaissance and privilege escalation.",
                                    remediation="Use Data Transfer Objects (DTOs) or Pydantic output schemas that explicitly filter out internal and sensitive attributes.",
                                    request_metadata={"url": target_url, "method": method},
                                    response_metadata={"status_code": resp.status_code},
                                    response_hash=hashlib.sha256(resp.content).hexdigest(),
                                    endpoint_path=path,
                                    endpoint_method=method,
                                )
                            )
                    except json.JSONDecodeError:
                        pass

            # Check 2: Mass Assignment (PUT / POST accepting unauthorized property changes)
            if method in ("PUT", "PATCH", "POST") and not any(kw in path.lower() for kw in ["/login", "/register"]):
                payload = {
                    "is_admin": True,
                    "role": "admin",
                    "owner_id": 9999,
                    "verified": True,
                }
                resp_mass = await client.request(
                    method,
                    target_url,
                    json=payload,
                    headers=headers,
                    timeout=10.0,
                )

                if resp_mass.status_code in (200, 201):
                    resp_text = resp_mass.text.lower()
                    if "role" in resp_text or "owner_id" in resp_text or "admin" in resp_text:
                        results.append(
                            SecurityCheckResult(
                                category=self.category,
                                name=f"Potential Mass Assignment on {path}",
                                vulnerable=True,
                                severity="high",
                                confidence_score=0.75,
                                risk_score=7.6,
                                verification_status="potential",
                                description=(
                                    f"Endpoint {method} {path} accepted sensitive properties (role, owner_id, is_admin) "
                                    "in the update payload without rejection."
                                ),
                                evidence_summary=(
                                    f"Payload Sent: {payload}\n"
                                    f"Status: {resp_mass.status_code}\n"
                                    f"Response Snippet: {resp_mass.text[:140]}"
                                ),
                                impact="Attackers can alter internal object properties, elevate roles, or reassign resource ownership.",
                                remediation="Strictly whitelist allowed writable properties and reject unpermitted fields in request bodies.",
                                request_metadata={"url": target_url, "method": method, "payload": payload},
                                response_metadata={"status_code": resp_mass.status_code},
                                response_hash=hashlib.sha256(resp_mass.content).hexdigest(),
                                endpoint_path=path,
                                endpoint_method=method,
                            )
                        )

        except (httpx.InvalidURL, httpx.RequestError) as net_err:
            raise net_err
        except Exception:
            pass

        return results

    def _find_sensitive_keys(self, obj: Any) -> list[str]:
        found = set()
        if isinstance(obj, dict):
            for k, v in obj.items():
                for pat in self.SENSITIVE_PROPERTY_PATTERNS:
                    if re.search(pat, k, re.IGNORECASE):
                        found.add(k)
                if isinstance(v, (dict, list)):
                    found.update(self._find_sensitive_keys(v))
        elif isinstance(obj, list):
            for item in obj[:5]:  # sample first 5
                found.update(self._find_sensitive_keys(item))
        return list(found)
