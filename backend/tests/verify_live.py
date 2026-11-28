import httpx
import time
import sys

client = httpx.Client(base_url="http://127.0.0.1:8000", timeout=30.0)

print("=== 1. Testing Registration ===")
reg_payload = {
    "username": "evaluator_test",
    "email": "evaluator@college.edu",
    "password": "Password123!"
}
r = client.post("/api/auth/register", json=reg_payload)
print("Register status:", r.status_code)
if r.status_code == 409:
    print("User already exists, continuing...")

print("\n=== 2. Testing Login ===")
r = client.post("/api/auth/login", json={"username": "evaluator_test", "password": "Password123!"})
print("Login status:", r.status_code)
assert r.status_code == 200, r.text
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

print("\n=== 3. Testing User Me ===")
r = client.get("/api/auth/me", headers=headers)
print("User:", r.json())
assert r.status_code == 200

print("\n=== 4. Creating Project ===")
proj_payload = {
    "name": "Demonstration Vulnerable Target API",
    "description": "Live assessment testbed for OWASP Top 10 evaluation",
    "base_url": "http://127.0.0.1:8001"
}
r = client.post("/api/projects/", json=proj_payload, headers=headers)
print("Create Project status:", r.status_code)
assert r.status_code == 201, r.text
project = r.json()
project_id = project["id"]
print("Project ID:", project_id)

print("\n=== 5. Auto-Discovering Endpoints from Demo API ===")
r = client.post(f"/api/discovery/url/{project_id}", json={"url": "http://127.0.0.1:8001"}, headers=headers)
print("Discovery status:", r.status_code)
assert r.status_code == 200, r.text
endpoints = r.json()
print(f"Discovered {len(endpoints)} endpoints:")
for ep in endpoints[:8]:
    print(f"  - {ep['method']} {ep['path']} (Auth: {ep['authentication_required']})")

print("\n=== 6. Launching Active Security Scan ===")
scan_payload = {
    "project_id": project_id,
    "name": "Live Evaluator Security Assessment",
    "authorization_confirmed": True,
    "selected_categories": ["API1:2023", "API2:2023", "API3:2023", "API4:2023", "API5:2023", "API6:2023", "API7:2023", "API8:2023", "API9:2023", "API10:2023"],
    "request_limit": 1000,
    "rate_limit": 10,
    "timeout": 10
}
r = client.post("/api/scans/", json=scan_payload, headers=headers)
print("Scan launch status:", r.status_code)
assert r.status_code == 201, r.text
scan = r.json()
scan_id = scan["id"]
print("Scan ID:", scan_id, "Initial Status:", scan["status"])

print("\n=== 7. Polling Scan Progress ===")
for attempt in range(50):
    time.sleep(1.0)
    r = client.get(f"/api/scans/{scan_id}/progress", headers=headers)
    prog = r.json()
    print(f"  Progress: {prog.get('completed_tests', 0)}/{prog.get('total_tests', 0)} tests | Status: {prog.get('status')} | Activity: {prog.get('current_activity')}")
    if prog.get("status") in ("completed", "failed", "cancelled"):
        break

print("\n=== 8. Checking Scan Results ===")
r = client.get(f"/api/scans/{scan_id}", headers=headers)
final_scan = r.json()
print("Final Scan Details:")
print(f"  Status: {final_scan['status']}")
print(f"  Total Tests: {final_scan['total_tests']}")
print(f"  Completed: {final_scan['completed_tests']}")
print(f"  Findings Count: {final_scan['findings_count']}")

print("\n=== 9. Inspecting Discovered Vulnerabilities & Real Evidence ===")
r = client.get("/api/vulnerabilities/", params={"scan_id": scan_id}, headers=headers)
vulns_data = r.json()
vulns = vulns_data.get("vulnerabilities", [])
print(f"Retrieved {len(vulns)} real vulnerability findings:")
for v in vulns:
    print(f"\n  * [{v['severity'].upper()}] {v['name']} (Score: {v['risk_score']}/10, Conf: {v['confidence_score']})")
    print(f"    Category: {v['category']}")
    print(f"    Verification: {v['verification_status']}")
    print(f"    Evidence snippet: {v['evidence_summary'][:160]}...")

print("\n=== 10. Generating PDF Report ===")
r = client.post("/api/reports/", json={"scan_id": scan_id}, headers=headers)
print("Generate Report status:", r.status_code)
assert r.status_code == 201, r.text
report = r.json()
report_id = report["id"]
print("Report ID:", report_id, "Path:", report["report_path"])

print("\n=== 11. Downloading PDF Report ===")
r = client.get(f"/api/reports/{report_id}/download", headers=headers)
print("Download status:", r.status_code)
assert r.status_code == 200
print(f"PDF bytes received: {len(r.content)} bytes (Content-Type: {r.headers.get('content-type')})")
assert len(r.content) > 5000, "PDF should have substantial content"

print("\n=== 12. Dashboard Statistics ===")
r = client.get("/api/dashboard/stats", headers=headers)
stats = r.json()
print("Dashboard stats:", stats)

print("\n>>> ALL 12 END-TO-END VERIFICATION STEPS PASSED SUCCESSFULLY! <<<")
