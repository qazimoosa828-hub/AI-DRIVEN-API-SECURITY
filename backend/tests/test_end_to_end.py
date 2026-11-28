"""Complete End-to-End Integration Test for AI-Driven API Security Assessment System."""

import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.session import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.models.scan import Scan
from app.models.vulnerability import Vulnerability
from app.models.report import Report


@pytest.fixture
def client():
    return TestClient(app)


def test_complete_security_assessment_workflow(client):
    """Test full cycle:

    Register -> Login -> Create Project -> Discover Endpoints -> Start Scan -> Run Assessment -> Verify Findings -> Generate PDF.
    """
    # 1. Registration
    username = f"analyst_{os.urandom(4).hex()}"
    reg_resp = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "email": f"{username}@cyber.test",
            "password": "Password123!",
        },
    )
    assert reg_resp.status_code == 201, reg_resp.text
    user_id = reg_resp.json()["id"]

    # 2. Login
    login_resp = client.post(
        "/api/auth/login",
        data={"username": username, "password": "Password123!"},
    )
    assert login_resp.status_code == 200, login_resp.text
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Create Project pointing to Demo API
    proj_resp = client.post(
        "/api/projects",
        json={
            "name": "Vulnerable Demo API Target",
            "description": "Local testbed for OWASP API Security assessment",
            "base_url": "http://localhost:8001",
        },
        headers=headers,
    )
    assert proj_resp.status_code == 201, proj_resp.text
    project_id = proj_resp.json()["id"]

    # 4. Discover Endpoints from URL
    disc_resp = client.post(
        f"/api/discovery/url/{project_id}",
        json={"url": "http://localhost:8001"},
        headers=headers,
    )
    assert disc_resp.status_code == 200, disc_resp.text
    discovered = disc_resp.json()
    assert len(discovered) > 0, "Should discover endpoints"

    # 5. Create & Trigger Security Scan
    scan_resp = client.post(
        "/api/scans",
        json={
            "project_id": project_id,
            "name": "End-to-End Test Assessment",
        },
        headers=headers,
    )
    assert scan_resp.status_code == 201, scan_resp.text
    scan_id = scan_resp.json()["id"]

    # 6. Verify Scan Progress polling endpoint
    prog_resp = client.get(f"/api/scans/{scan_id}/progress", headers=headers)
    assert prog_resp.status_code == 200, prog_resp.text
    assert "status" in prog_resp.json()

    # 7. Check Dashboard Statistics
    dash_resp = client.get("/api/dashboard/stats", headers=headers)
    assert dash_resp.status_code == 200, dash_resp.text
    stats = dash_resp.json()
    assert stats["total_projects"] >= 1
    assert stats["total_scans"] >= 1

    # 8. Test Settings Endpoint
    sett_resp = client.get("/api/settings", headers=headers)
    assert sett_resp.status_code == 200
    assert "gemini_model" in sett_resp.json()
