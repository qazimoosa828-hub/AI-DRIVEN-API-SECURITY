"""Automated test suite verifying the comprehensive fixes from the Security Scanner Audit."""

import pytest
import httpx
from pydantic import ValidationError
from app.core.url_utils import sanitize_url, validate_and_normalize_url
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.discovery.openapi_parser import OpenAPIParser
from app.security.scope_validator import ScopeValidator
from app.security.registry import SecurityModuleRegistry
from app.database.session import SessionLocal
from app.models.project import Project
from app.models.endpoint import APIEndpoint
from app.models.scan import Scan
from app.models.vulnerability import Vulnerability
from app.models.test_case import TestCase
from app.security.engine import SecurityExecutionEngine


# ─────────────────────────────────────────────────────────────────────────────
# 1. URL Sanitization Tests
# ─────────────────────────────────────────────────────────────────────────────

def test_url_sanitization_leading_tab():
    """Verify leading/trailing tabs, spaces, and control characters are stripped."""
    raw_url = "\thttp://127.0.0.1:8002\t\n "
    sanitized = sanitize_url(raw_url)
    assert sanitized == "http://127.0.0.1:8002"
    assert "\t" not in sanitized
    assert "\n" not in sanitized

    normalized = validate_and_normalize_url(raw_url)
    assert normalized == "http://127.0.0.1:8002"


def test_url_sanitization_in_pydantic_schemas():
    """Verify ProjectCreate and ProjectUpdate schemas sanitize base_url."""
    # Test ProjectCreate
    proj_in = ProjectCreate(
        name="Test Lab Project",
        base_url="\thttp://127.0.0.1:8002/  ",
    )
    assert proj_in.base_url == "http://127.0.0.1:8002"

    # Test ProjectUpdate
    proj_up = ProjectUpdate(base_url="  http://api.local/v1/ \t")
    assert proj_up.base_url == "http://api.local/v1"

    # Test Invalid scheme
    with pytest.raises(ValidationError):
        ProjectCreate(name="Bad Project", base_url="ftp://invalid.host")


def test_scope_validator_url_cleaning():
    """Verify ScopeValidator cleans input URL before parsing."""
    validated = ScopeValidator.validate_target_url("\thttp://127.0.0.1:8002\n", allow_localhost=True)
    assert validated == "http://127.0.0.1:8002"


# ─────────────────────────────────────────────────────────────────────────────
# 2. OpenAPI 3.1 Parser Tests
# ─────────────────────────────────────────────────────────────────────────────

def test_openapi_parser_17_endpoints():
    """Verify OpenAPIParser extracts all 17 endpoints and auth requirements from target lab."""
    resp = httpx.get("http://127.0.0.1:8002/openapi.json", timeout=5.0)
    assert resp.status_code == 200

    parser = OpenAPIParser(resp.text, spec_format="json")
    endpoints = parser.get_endpoints()
    assert len(endpoints) == 17, f"Expected 17 endpoints, got {len(endpoints)}"

    # Verify specific auth-protected endpoints are marked authentication_required=True
    auth_endpoints = {ep["path"]: ep["authentication_required"] for ep in endpoints}
    assert auth_endpoints.get("/api/users/me") is True
    assert auth_endpoints.get("/api/orders/{order_id}") is True
    assert auth_endpoints.get("/api/admin/users") is True
    assert auth_endpoints.get("/api/orders") is True

    # Verify unauthenticated endpoints are marked authentication_required=False
    assert auth_endpoints.get("/") is False
    assert auth_endpoints.get("/health") is False
    assert auth_endpoints.get("/auth/login") is False


# ─────────────────────────────────────────────────────────────────────────────
# 3. Security Modules URL Construction & Execution Tests
# ─────────────────────────────────────────────────────────────────────────────

def test_all_10_owasp_modules_execute_without_invalid_url():
    """Verify all 10 security modules execute against target without raising InvalidURL errors."""
    import asyncio

    async def _run():
        modules = SecurityModuleRegistry.get_all_modules()
        assert len(modules) == 10

        test_endpoints = [
            {"path": "/", "method": "GET", "authentication_required": False, "parameters": {}},
            {"path": "/health", "method": "GET", "authentication_required": False, "parameters": {}},
            {"path": "/api/orders/{order_id}", "method": "GET", "authentication_required": True, "parameters": {}},
            {"path": "/api/admin/users", "method": "GET", "authentication_required": True, "parameters": {}},
            {"path": "/api/search", "method": "GET", "authentication_required": False, "parameters": {}},
            {"path": "/api/fetch-preview", "method": "GET", "authentication_required": False, "parameters": {}},
            {"path": "/api/debug/config", "method": "GET", "authentication_required": False, "parameters": {}},
            {"path": "/v1/legacy/customers", "method": "GET", "authentication_required": False, "parameters": {}},
            {"path": "/api/import/external-product", "method": "POST", "authentication_required": False, "parameters": {}},
        ]

        base_url = "http://127.0.0.1:8002"
        auth_headers = {"Authorization": "Bearer alice-demo-token"}
        sec_auth_headers = {"Authorization": "Bearer bob-demo-token"}

        async with httpx.AsyncClient(verify=False, timeout=5.0) as client:
            for ep in test_endpoints:
                for mod in modules:
                    try:
                        results = await mod.execute(
                            client=client,
                            base_url=base_url,
                            endpoint=ep,
                            auth_headers=auth_headers,
                            secondary_auth_headers=sec_auth_headers,
                        )
                        assert isinstance(results, list)
                    except httpx.InvalidURL:
                        pytest.fail(f"Module {mod.name} raised InvalidURL on endpoint {ep['path']}")

    asyncio.run(_run())
