"""API7:2023 — Server-Side Request Forgery (SSRF) Checker."""

import hashlib
from typing import Any, Optional
import httpx

from app.security.base import BaseSecurityCheck, SecurityCheckResult


class SSRFChecker(BaseSecurityCheck):
    """Detects endpoints that accept external URLs without validation (SSRF indicators)."""

    category = "API7:2023"
    name = "Server-Side Request Forgery (SSRF)"
    description = (
        "Identifies endpoints accepting URL parameters or payloads and verifies whether the server "
        "improperly parses, processes, or relays requests to untrusted or loopback destinations."
    )
    severity = "high"

    URL_PARAM_NAMES = ["url", "target", "uri", "webhook", "callback", "redirect", "dest", "feed", "link", "fetch"]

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

        # Check if path or parameters indicate URL fetching functionality
        path_lower = path.lower()
        has_url_path = any(kw in path_lower for kw in ["fetch", "preview", "proxy", "webhook", "import", "download", "url"])

        # Inspect endpoint parameters & schema
        params = endpoint.get("parameters", {}).get("params", [])
        has_url_param = any(p.get("name", "").lower() in self.URL_PARAM_NAMES for p in params)

        if not has_url_path and not has_url_param:
            return results

        import re
        sample_id = "101" if "order" in path.lower() else "alice" if "user" in path.lower() else "1"
        test_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", sample_id, path)
        target_url = f"{clean_base}{test_path}"
        headers = auth_headers or {}

        try:
            # Safe probe: Send safe dummy URL and examine if server accepts it
            safe_test_url = "http://example.com/api-security-probe"

            if method == "POST":
                payload = {"url": safe_test_url, "target": safe_test_url, "callback": safe_test_url}
                resp = await client.post(target_url, json=payload, headers=headers, timeout=8.0)
            else:
                resp = await client.get(f"{target_url}?url={safe_test_url}", headers=headers, timeout=8.0)

            # Check if response reflects URL parsing or processing
            if resp.status_code in (200, 201, 202):
                text_lower = resp.text.lower()
                if "example.com" in text_lower or "url accepted" in text_lower or "hostname" in text_lower or "scheme" in text_lower:
                    results.append(
                        SecurityCheckResult(
                            category=self.category,
                            name=f"Potential SSRF Input Vector on {path}",
                            vulnerable=True,
                            severity="high",
                            confidence_score=0.8,
                            risk_score=7.9,
                            verification_status="potential",
                            description=(
                                f"Endpoint {method} {path} accepts URL inputs and processes them server-side. "
                                "If outgoing requests are not strictly restricted, attackers can trigger SSRF against internal services."
                            ),
                            evidence_summary=(
                                f"Target: {method} {target_url}\n"
                                f"Status Code: {resp.status_code}\n"
                                f"Injected URL: {safe_test_url}\n"
                                f"Response evidence snippet: {resp.text[:140]}"
                            ),
                            impact="Attackers can pivot through the API server to scan internal network infrastructure, cloud metadata (169.254.169.254), or bypass firewall perimeters.",
                            remediation="Implement strict URL whitelisting, validate DNS resolution against private IP ranges (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 127.0.0.0/8), and disable HTTP redirects on outbound clients.",
                            request_metadata={"url": target_url, "method": method, "injected_url": safe_test_url},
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
