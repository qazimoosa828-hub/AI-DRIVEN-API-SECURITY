"""Direct unit and verification tests for all 10 OWASP API Security testing modules."""

import os
import sys
import pytest
import httpx

import importlib.util
demo_main_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "demo-api", "app", "main.py"))
spec = importlib.util.spec_from_file_location("demo_app_module", demo_main_path)
demo_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo_module)
demo_app = demo_module.app
from app.security.bola import BOLAChecker
from app.security.authentication import AuthenticationChecker
from app.security.property_authorization import PropertyAuthorizationChecker
from app.security.resource_consumption import ResourceConsumptionChecker
from app.security.function_authorization import FunctionAuthorizationChecker
from app.security.business_flows import BusinessFlowsChecker
from app.security.ssrf import SSRFChecker
from app.security.misconfiguration import SecurityMisconfigurationChecker
from app.security.inventory import InventoryManagementChecker
from app.security.unsafe_consumption import UnsafeConsumptionChecker
from app.reporting.pdf_generator import PDFReportGenerator


def test_all_10_owasp_modules_against_demo_api():
    """Verify all 10 OWASP modules accurately detect vulnerabilities against the vulnerable demo target."""
    import asyncio

    async def _runner():
        transport = httpx.ASGITransport(app=demo_app)
        base_url = "http://testserver"

        async with httpx.AsyncClient(transport=transport, base_url=base_url) as client:
            # Obtain user1 & user2 tokens from demo API
            r1 = await client.post("/api/auth/login", json={"username": "user1", "password": "password123"})
            t1 = r1.json()["token"]
            headers1 = {"Authorization": f"Bearer {t1}"}

            r2 = await client.post("/api/auth/login", json={"username": "user2", "password": "password456"})
            t2 = r2.json()["token"]
            headers2 = {"Authorization": f"Bearer {t2}"}

            # 1. BOLA Check (API1)
            bola = BOLAChecker()
            bola_res = await bola.execute(
                client, base_url, {"path": "/api/items/{item_id}", "method": "GET"},
                auth_headers=headers1, secondary_auth_headers=headers2
            )
            assert len(bola_res) > 0, "BOLA check should detect vulnerability"
            assert bola_res[0].vulnerable is True
            assert bola_res[0].category == "API1:2023"

            # 2. Authentication Check (API2)
            auth = AuthenticationChecker()
            auth_res = await auth.execute(
                client, base_url, {"path": "/api/users/{target_id}", "method": "GET", "authentication_required": True}
            )
            assert len(auth_res) > 0, "Authentication check should detect missing auth"
            assert auth_res[0].vulnerable is True

            # 3. Property Authorization Check (API3)
            prop = PropertyAuthorizationChecker()
            prop_res = await prop.execute(
                client, base_url, {"path": "/api/users/me", "method": "GET"}, auth_headers=headers1
            )
            assert len(prop_res) > 0, "Property check should detect SSN/sensitive data leak"
            assert prop_res[0].vulnerable is True

            # 4. Resource Consumption Check (API4)
            res_chk = ResourceConsumptionChecker()
            res_results = await res_chk.execute(
                client, base_url, {"path": "/api/search", "method": "GET"}, auth_headers=headers1
            )
            assert len(res_results) > 0, "Resource consumption check should run"

            # 5. Function Authorization Check (API5)
            func = FunctionAuthorizationChecker()
            func_res = await func.execute(
                client, base_url, {"path": "/api/admin/users", "method": "GET"}, auth_headers=headers1
            )
            assert len(func_res) > 0, "Function auth check should detect unprivileged access to admin"
            assert func_res[0].vulnerable is True

            # 6. Business Flows Check (API6)
            biz = BusinessFlowsChecker()
            biz_res = await biz.execute(
                client, base_url, {"path": "/api/orders", "method": "POST"}, auth_headers=headers1
            )
            assert len(biz_res) > 0, "Business flow check should detect lack of velocity throttling"

            # 7. SSRF Check (API7)
            ssrf = SSRFChecker()
            ssrf_res = await ssrf.execute(
                client, base_url, {"path": "/api/fetch-url", "method": "POST", "parameters": {"params": [{"name": "url"}]}},
                auth_headers=headers1
            )
            assert len(ssrf_res) > 0, "SSRF check should detect URL processing"
            assert ssrf_res[0].vulnerable is True

            # 8. Misconfiguration Check (API8)
            misc = SecurityMisconfigurationChecker()
            misc_res = await misc.execute(
                client, base_url, {"path": "/api/users/me", "method": "GET"}, auth_headers=headers1
            )
            assert len(misc_res) > 0, "Misconfiguration check should detect wildcard CORS"

            # 9. Inventory Check (API9)
            inv = InventoryManagementChecker()
            inv_res = await inv.execute(
                client, base_url, {"path": "/", "method": "GET"}, auth_headers=headers1
            )
            assert len(inv_res) > 0, "Inventory check should detect docs or admin config"

            # 10. Unsafe Consumption Check (API10)
            unsafe = UnsafeConsumptionChecker()
            unsafe_res = await unsafe.execute(
                client, base_url, {"path": "/api/query", "method": "GET"}, auth_headers=headers1
            )
            assert len(unsafe_res) > 0, "Unsafe consumption check should detect canary reflection"

    asyncio.run(_runner())


def test_pdf_report_generation(tmp_path):
    """Verify ReportLab PDF generation compiles without errors."""
    output_pdf = str(tmp_path / "test_report.pdf")
    PDFReportGenerator.generate_report(
        scan_data={"id": "test-scan-uuid", "name": "Academic Demo Scan", "total_endpoints": 10, "total_tests": 100},
        project_data={"name": "Demo Target Project", "base_url": "http://localhost:8001"},
        vulnerabilities=[
            {
                "category": "API1:2023",
                "name": "Broken Object Level Authorization (BOLA)",
                "severity": "critical",
                "risk_score": 9.2,
                "description": "User 2 accessed User 1 object without authorization check.",
                "impact": "Data exfiltration across customer boundaries.",
                "remediation": "Validate owner ID at database query level.",
                "evidence_summary": "Status: 200 OK, Body: {'id': 1, 'name': 'User1 Item A'}",
                "endpoint_path": "/api/items/{id}",
                "endpoint_method": "GET",
            }
        ],
        output_filepath=output_pdf,
    )
    assert os.path.exists(output_pdf), "PDF report must be created"
    assert os.path.getsize(output_pdf) > 1000, "PDF report must have valid non-empty content"
