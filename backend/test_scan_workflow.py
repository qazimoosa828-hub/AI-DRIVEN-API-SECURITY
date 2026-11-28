import time
import httpx

client = httpx.Client(base_url="http://127.0.0.1:8000")

# 1. Login
login = client.post("/api/auth/login", data={"username": "testuser1", "password": "Password123!"})
token = login.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 2. Get or create project targeting demo API
projects_res = client.get("/api/projects", headers=headers)
demo_proj = None
for p in projects_res.json()["projects"]:
    if "8001" in p["base_url"]:
        demo_proj = p
        break

if not demo_proj:
    p_create = client.post(
        "/api/projects",
        headers=headers,
        json={
            "name": "Demo Target API",
            "base_url": "http://localhost:8001",
            "description": "Target API on port 8001",
        },
    )
    demo_proj = p_create.json()

proj_id = demo_proj["id"]
print(f"Target Project: {demo_proj['name']} ({demo_proj['base_url']}) ID: {proj_id}")

# 3. Discover endpoints
disc_res = client.post(f"/api/discovery/url/{proj_id}", headers=headers, json={"url": "http://localhost:8001"})
print(f"Discovered {len(disc_res.json())} endpoints")

# 4. Launch Scan
scan_res = client.post(
    "/api/scans",
    headers=headers,
    json={"project_id": proj_id, "name": "End-to-End Verification Scan"},
)
scan_id = scan_res.json()["id"]
print(f"Started Scan: {scan_id} (Initial status: {scan_res.json()['status']})")

# 5. Monitor Live Progress
start_time = time.time()
last_progress = -1
while time.time() - start_time < 90:
    prog_res = client.get(f"/api/scans/{scan_id}/progress", headers=headers)
    prog = prog_res.json()
    status = prog.get("status")
    total = prog.get("total_tests", 0)
    completed = prog.get("completed_tests", 0)
    findings = prog.get("findings_count", 0)
    activity = prog.get("current_activity", "")
    pct = int((completed / total * 100)) if total > 0 else 0

    if pct != last_progress or status == "completed":
        print(
            f"  [TIME {int(time.time() - start_time)}s] Progress: {completed}/{total} ({pct}%) | Status: {status} | Findings: {findings} | Act: {activity[:50]}"
        )
        last_progress = pct

    if status in ("completed", "failed", "cancelled"):
        break
    time.sleep(1.0)

print(f"\nScan finished in {int(time.time() - start_time)}s with final status: {status}")
assert status == "completed", f"Expected completed, got {status}"
assert completed > 0, "Completed tests must be > 0"
assert findings > 0, "Findings count must be > 0"

# 6. Verify Findings and Evidence
vulns_res = client.get(f"/api/vulnerabilities?scan_id={scan_id}", headers=headers)
vulns = vulns_res.json()["vulnerabilities"]
print(f"Verified {len(vulns)} vulnerability findings persisted.")
assert len(vulns) > 0

for v in vulns[:3]:
    print(f"  - [{v['severity']}] {v['name']} (Score: {v['risk_score']})")
    print(f"    Evidence snippet: {v['evidence_summary'][:80]}...")
    assert v["evidence_summary"], "Vulnerability must contain real HTTP evidence"

# 7. Generate PDF Report
rep_create = client.post("/api/reports", headers=headers, json={"scan_id": scan_id})
print(f"Report generation status: {rep_create.status_code}")
assert rep_create.status_code == 201
rep_id = rep_create.json()["id"]

# 8. Download PDF Report
rep_dl = client.get(f"/api/reports/{rep_id}/download", headers=headers)
print(f"PDF Download status: {rep_dl.status_code}, size: {len(rep_dl.content)} bytes")
assert rep_dl.status_code == 200
assert rep_dl.content.startswith(b"%PDF"), "File must be valid PDF"

print("\nALL STEP 4 VERIFICATION CRITERIA SATISFIED 100%!")
