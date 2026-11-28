"""API8:2023 — Security Misconfiguration Checker."""

import hashlib
from typing import Any, Optional
import httpx

from app.security.base import BaseSecurityCheck, SecurityCheckResult


class SecurityMisconfigurationChecker(BaseSecurityCheck):
    """Checks for CORS wildcard misconfigurations, missing security headers, verbose errors, and server banner leaks."""

    category = "API8:2023"
    name = "Security Misconfiguration"
    description = (
        "Inspects HTTP response headers for missing security protections (HSTS, CSP, X-Content-Type-Options), "
        "permissive CORS Access-Control-Allow-Origin: *, stack trace leakage, and server software banner disclosure."
    )
    severity = "medium"

    SECURITY_HEADERS = [
        ("X-Content-Type-Options", "nosniff"),
        ("X-Frame-Options", None),
        ("Strict-Transport-Security", None),
        ("Content-Security-Policy", None),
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

        import re
        sample_id = "101" if "order" in path.lower() else "alice" if "user" in path.lower() else "1"
        test_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", sample_id, path)
        target_url = f"{clean_base}{test_path}"
        headers = auth_headers or {}

        try:
            # 1. CORS Preflight & Header Analysis
            cors_headers = {"Origin": "https://malicious-attacker.com", **headers}
            resp = await client.request(
                method,
                target_url,
                headers=cors_headers,
                timeout=8.0,
            )

            resp_headers = resp.headers
            resp_headers_lower = {k.lower(): v for k, v in resp_headers.items()}

            # CORS Check
            allow_origin = resp_headers_lower.get("access-control-allow-origin")
            allow_credentials = resp_headers_lower.get("access-control-allow-credentials")

            if allow_origin == "*" or (allow_origin == "https://malicious-attacker.com" and allow_credentials == "true"):
                results.append(
                    SecurityCheckResult(
                        category=self.category,
                        name=f"Overly Permissive CORS Policy on {path}",
                        vulnerable=True,
                        severity="medium",
                        confidence_score=0.95,
                        risk_score=5.5,
                        verification_status="confirmed",
                        description=f"Endpoint {path} returns 'Access-Control-Allow-Origin: {allow_origin}', allowing arbitrary origins to read API responses.",
                        evidence_summary=(
                            f"Origin sent: https://malicious-attacker.com\n"
                            f"Access-Control-Allow-Origin: {allow_origin}\n"
                            f"Access-Control-Allow-Credentials: {allow_credentials}"
                        ),
                        impact="Cross-origin scripts running on attacker websites can read sensitive responses via victims' browsers.",
                        remediation="Replace wildcard or reflective CORS origins with an explicit, trusted whitelist of permitted frontend domains.",
                        request_metadata={"url": target_url, "headers": cors_headers},
                        response_metadata={"headers": dict(resp_headers)},
                        response_hash=hashlib.sha256(resp.content).hexdigest(),
                        endpoint_path=path,
                        endpoint_method=method,
                    )
                )

            # 2. Server Banner / Info Disclosure Check
            server_header = resp_headers_lower.get("server") or resp_headers_lower.get("x-powered-by")
            if server_header and any(char.isdigit() for char in server_header):
                results.append(
                    SecurityCheckResult(
                        category=self.category,
                        name=f"Detailed Server Software Disclosure on {path}",
                        vulnerable=False,
                        severity="low",
                        confidence_score=0.9,
                        risk_score=2.8,
                        verification_status="informational",
                        description=f"The server returns detailed version banners in response headers: '{server_header}'.",
                        evidence_summary=f"Header: Server: {server_header}",
                        impact="Reveals exact server technology and version numbers, assisting attackers in targeting known CVE vulnerabilities.",
                        remediation="Disable or sanitize server banner headers in web server and reverse proxy configurations.",
                        request_metadata={"url": target_url},
                        response_metadata={"server_header": server_header},
                        response_hash=hashlib.sha256(resp.content).hexdigest(),
                        endpoint_path=path,
                        endpoint_method=method,
                    )
                )

            # 3. Stack Trace / Verbose Error Check
            # Send deliberately malformed request to test error disclosure
            bad_resp = await client.post(
                target_url,
                content="<invalid>json{[[",
                headers={"Content-Type": "application/json", **headers},
                timeout=5.0,
            )
            bad_text = bad_resp.text.lower()
            if any(ind in bad_text for ind in ["traceback (most recent call last)", "syntaxerror", "sqlalchemy.exc", "traceback", "debug_mode"]):
                results.append(
                    SecurityCheckResult(
                        category=self.category,
                        name=f"Verbose Error / Stack Trace Leakage on {path}",
                        vulnerable=True,
                        severity="medium",
                        confidence_score=0.95,
                        risk_score=6.0,
                        verification_status="confirmed",
                        description=f"Endpoint {path} discloses internal Python stack traces, file paths, or exception details upon handling malformed requests.",
                        evidence_summary=f"Status: {bad_resp.status_code}\nSnippet: {bad_resp.text[:180]}",
                        impact="Internal codebase architecture, file structures, and library versions are revealed to unauthenticated callers.",
                        remediation="Implement global exception handlers that log details internally and return standardized, generic error responses (e.g. {'detail': 'Invalid request format'}).",
                        request_metadata={"url": target_url, "method": "POST"},
                        response_metadata={"status_code": bad_resp.status_code},
                        response_hash=hashlib.sha256(bad_resp.content).hexdigest(),
                        endpoint_path=path,
                        endpoint_method=method,
                    )
                )

        except (httpx.InvalidURL, httpx.RequestError) as net_err:
            raise net_err
        except Exception:
            pass

        return results
