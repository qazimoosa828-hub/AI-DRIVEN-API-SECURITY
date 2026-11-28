"""API1:2023 — Broken Object Level Authorization (BOLA) Checker."""

import hashlib
import json
from typing import Any, Optional
import httpx

from app.security.base import BaseSecurityCheck, SecurityCheckResult


class BOLAChecker(BaseSecurityCheck):
    """Checks whether an endpoint permits access to unauthorized object identifiers."""

    category = "API1:2023"
    name = "Broken Object Level Authorization (BOLA)"
    description = (
        "Tests if a user can access objects belonging to other users by manipulating object IDs."
    )
    severity = "critical"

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

        # Identify path parameters representing object IDs like {id}, {item_id}, {user_id}, {order_id}
        if "{" not in path or "}" not in path:
            return results

        # Only test read/update methods for BOLA
        if method not in ("GET", "PUT", "PATCH", "DELETE"):
            return results

        # Test object ID variation
        # Case A: Cross-user test with two identities if secondary auth provided
        test_ids = ["101", "102", "1", "2", "3", "100"]

        for obj_id in test_ids[:4]:
            # Replace placeholder with test ID
            import re
            test_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", obj_id, path)
            target_url = f"{clean_base}{test_path}"

            try:
                # 1. Request with primary identity
                req_kwargs = {"headers": auth_headers or {}, "timeout": 10.0}
                if method in ("PUT", "PATCH"):
                    req_kwargs["json"] = {"status": "delivered", "state": "completed"}

                resp1 = await client.request(
                    method,
                    target_url,
                    **req_kwargs,
                )

                # 2. If secondary auth headers exist, compare cross-identity access
                if secondary_auth_headers:
                    sec_kwargs = {"headers": secondary_auth_headers, "timeout": 10.0}
                    if method in ("PUT", "PATCH"):
                        sec_kwargs["json"] = {"status": "delivered", "state": "completed"}

                    resp2 = await client.request(
                        method,
                        target_url,
                        **sec_kwargs,
                    )

                    # BOLA indicator: Both distinct user tokens successfully access/modify the same object
                    if resp1.status_code == 200 and resp2.status_code == 200:
                        # Compare response bodies
                        data1 = resp1.text
                        data2 = resp2.text
                        if data1 == data2 and len(data1) > 10:
                            results.append(
                                SecurityCheckResult(
                                    category=self.category,
                                    name=f"Confirmed BOLA on {path}",
                                    vulnerable=True,
                                    severity="critical",
                                    confidence_score=0.9,
                                    risk_score=9.2,
                                    verification_status="confirmed",
                                    description=(
                                        f"Endpoint {method} {path} allows User 2 to access the exact same object resource ({obj_id}) as User 1 without object-level authorization checks."
                                    ),
                                    evidence_summary=(
                                        f"Request URL: {target_url}\n"
                                        f"User 1 Status: {resp1.status_code}\n"
                                        f"User 2 Status: {resp2.status_code}\n"
                                        f"Both responses matched identical content length ({len(data1)} bytes).\n"
                                        f"Sample snippet: {data1[:120]}..."
                                    ),
                                    impact="Attackers can read, modify, or delete sensitive records belonging to other users simply by changing object IDs in the URL.",
                                    remediation="Implement strict authorization checks verifying that the authenticated user owns or has explicit permission to access the requested resource ID before fulfilling the request.",
                                    request_metadata={"url": target_url, "method": method, "tested_id": obj_id},
                                    response_metadata={"status_code": resp2.status_code, "headers": dict(resp2.headers)},
                                    response_hash=hashlib.sha256(data2.encode()).hexdigest(),
                                    endpoint_path=path,
                                    endpoint_method=method,
                                )
                            )
                            break  # Finding discovered

                # If no secondary auth provided, check if object endpoint is accessible with arbitrary IDs without auth
                elif not auth_headers and resp1.status_code == 200:
                    results.append(
                        SecurityCheckResult(
                            category=self.category,
                            name=f"Potential Object Authorization Exposure on {path}",
                            vulnerable=True,
                            severity="high",
                            confidence_score=0.7,
                            risk_score=7.8,
                            verification_status="potential",
                            description=f"Endpoint {method} {path} returned HTTP 200 for object identifier '{obj_id}' without requiring authentication.",
                            evidence_summary=f"URL: {target_url} returned HTTP 200 OK. Body snippet: {resp1.text[:100]}",
                            impact="Unauthenticated users may enumerate and access private object data.",
                            remediation="Require authentication and enforce object-level ownership checks.",
                            request_metadata={"url": target_url, "method": method},
                            response_metadata={"status_code": resp1.status_code},
                            response_hash=hashlib.sha256(resp1.content).hexdigest(),
                            endpoint_path=path,
                            endpoint_method=method,
                        )
                    )
                    break

            except (httpx.InvalidURL, httpx.RequestError) as net_err:
                raise net_err
            except Exception:
                continue

        return results
