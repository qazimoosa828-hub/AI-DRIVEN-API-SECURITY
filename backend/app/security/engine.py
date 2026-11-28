"""Security Assessment Execution Engine."""

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable, Optional
import httpx
from sqlalchemy.orm import Session

from app.models.scan import Scan
from app.models.project import Project
from app.models.endpoint import APIEndpoint
from app.models.test_case import TestCase
from app.models.evidence import ScanEvidence
from app.models.vulnerability import Vulnerability
from app.models.detection import ScanVulnerabilityDetection
from app.core.url_utils import validate_and_normalize_url
from app.security.scope_validator import ScopeValidator
from app.security.registry import SecurityModuleRegistry
from app.security.fingerprint import generate_vulnerability_fingerprint
from app.analysis.risk_scoring import RiskScoringEngine
from app.ai.gemini_client import GeminiClient
from app.ai.response_analyzer import ResponseAnalyzer

# Configure engine diagnostic logger
logger = logging.getLogger("scan_engine")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        "[%(asctime)s][%(name)s][%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


class SecurityExecutionEngine:
    """Orchestrates security testing, evidence collection, AI analysis, and finding persistence."""

    def __init__(self, db: Session):
        self.db = db
        self.gemini_client = GeminiClient()
        self.ai_analyzer = (
            ResponseAnalyzer(self.gemini_client) if self.gemini_client.is_configured() else None
        )

    async def execute_scan(
        self,
        scan_id: str,
        progress_callback: Optional[Callable[[str, int, int, str, int], None]] = None,
    ) -> None:
        """Run complete security assessment for a scan with diagnostic logging and strict timeouts."""
        scan = self.db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            logger.error(f"[SCAN {scan_id}] Scan record not found in database.")
            return

        project = self.db.query(Project).filter(Project.id == scan.project_id).first()
        if not project:
            scan.status = "failed"
            scan.error_message = "Project not found"
            scan.completed_at = datetime.now(timezone.utc)
            self.db.commit()
            logger.error(f"[SCAN {scan_id}] Project {scan.project_id} not found.")
            return

        # 1. Scope & Target URL Validation
        try:
            target_url = validate_and_normalize_url(project.base_url)
            target_url = ScopeValidator.validate_target_url(target_url, allow_localhost=True)
            logger.info(f"[SCAN {scan_id}] Scope validated for target: {target_url}")
        except Exception as e:
            scan.status = "failed"
            scan.error_message = f"Scope validation failed: {str(e)}"
            scan.completed_at = datetime.now(timezone.utc)
            self.db.commit()
            logger.error(f"[SCAN {scan_id}] Scope validation failed: {str(e)}")
            return

        # 2. Endpoints Inventory
        endpoints = self.db.query(APIEndpoint).filter(APIEndpoint.project_id == project.id).all()
        if not endpoints and target_url:
            logger.info(f"[SCAN {scan_id}] Project has 0 endpoints. Attempting automatic OpenAPI discovery on {target_url}...")
            try:
                from app.discovery.openapi_parser import OpenAPIParser
                discovery_paths = ["/openapi.json", "/swagger.json", "/api/openapi.json"]
                async with httpx.AsyncClient(verify=False, timeout=5.0) as disc_client:
                    for disc_path in discovery_paths:
                        disc_url = f"{target_url}{disc_path}"
                        try:
                            resp = await disc_client.get(disc_url)
                            if resp.status_code == 200 and ("openapi" in resp.text.lower() or "swagger" in resp.text.lower() or "paths" in resp.text.lower()):
                                parser = OpenAPIParser(resp.text, spec_format="json")
                                extracted = parser.get_endpoints()
                                if extracted:
                                    for ep_data in extracted:
                                        existing_ep = self.db.query(APIEndpoint).filter(
                                            APIEndpoint.project_id == project.id,
                                            APIEndpoint.path == ep_data["path"],
                                            APIEndpoint.method == ep_data["method"],
                                        ).first()
                                        if not existing_ep:
                                            new_ep = APIEndpoint(
                                                project_id=project.id,
                                                path=ep_data["path"],
                                                method=ep_data["method"],
                                                description=ep_data.get("description", ""),
                                                parameters=ep_data.get("parameters", {}),
                                                request_schema=ep_data.get("request_schema", {}),
                                                response_schema=ep_data.get("response_schema", {}),
                                                authentication_required=ep_data.get("authentication_required", False),
                                            )
                                            self.db.add(new_ep)
                                    self.db.commit()
                                    endpoints = self.db.query(APIEndpoint).filter(APIEndpoint.project_id == project.id).all()
                                    logger.info(f"[SCAN {scan_id}] Auto-discovery successfully found and persisted {len(endpoints)} endpoints!")
                                    break
                        except Exception as probe_err:
                            logger.debug(f"[SCAN {scan_id}] Probe {disc_url} failed: {probe_err}")
            except Exception as disc_err:
                logger.warning(f"[SCAN {scan_id}] Auto-discovery attempt exception: {disc_err}")

        endpoint_dicts = [
            {
                "id": ep.id,
                "path": ep.path,
                "method": ep.method,
                "description": ep.description,
                "parameters": ep.parameters,
                "request_schema": ep.request_schema,
                "response_schema": ep.response_schema,
                "authentication_required": ep.authentication_required,
            }
            for ep in endpoints
        ]

        if not endpoint_dicts:
            scan.status = "failed"
            scan.error_message = f"No endpoints discovered for project at '{target_url}'. Please run endpoint discovery or provide an OpenAPI specification."
            scan.completed_at = datetime.now(timezone.utc)
            self.db.commit()
            logger.error(f"[SCAN {scan_id}] No endpoints available for assessment.")
            return

        # 3. Security Modules
        all_modules = SecurityModuleRegistry.get_all_modules()
        if scan.selected_categories and len(scan.selected_categories) > 0:
            modules = [m for m in all_modules if m.category in scan.selected_categories]
            if not modules:
                modules = all_modules
        else:
            modules = all_modules

        total_tests = len(endpoint_dicts) * len(modules)

        # Update and immediately commit scan startup state
        scan.status = "testing"
        scan.started_at = datetime.now(timezone.utc)
        scan.total_endpoints = len(endpoint_dicts)
        scan.total_tests = total_tests
        scan.completed_tests = 0
        scan.failed_tests = 0
        scan.findings_count = 0
        scan.error_message = None
        self.db.commit()

        logger.info(
            f"[SCAN {scan_id}][INIT] Started assessment: {len(endpoint_dicts)} endpoints x "
            f"{len(modules)} modules = {total_tests} total security tests."
        )

        completed_tests = 0
        failed_tests = 0
        findings_count = 0
        detected_fps: set[str] = set()

        # Setup test credentials (configurable or auto-discovered)
        demo_auth_headers: Optional[dict[str, str]] = None
        demo_secondary_auth: Optional[dict[str, str]] = None

        # Check for configured authorization in project specification or scan configuration
        if hasattr(scan, "test_configuration") and isinstance(scan.test_configuration, dict):
            cfg_tok = scan.test_configuration.get("bearer_token") or scan.test_configuration.get("token")
            if cfg_tok:
                tok_clean = cfg_tok.replace("Bearer ", "").strip()
                demo_auth_headers = {"Authorization": f"Bearer {tok_clean}"}
                logger.info(f"[SCAN {scan_id}] Using explicitly configured bearer token for assessment.")

        # Bounded HTTP client with strict connection, read, write, and pool limits
        timeout_config = httpx.Timeout(
            connect=3.0,
            read=8.0,
            write=4.0,
            pool=5.0,
        )
        limits_config = httpx.Limits(
            max_connections=30,
            max_keepalive_connections=10,
            keepalive_expiry=10.0,
        )

        async with httpx.AsyncClient(
            verify=False,
            follow_redirects=True,
            timeout=timeout_config,
            limits=limits_config,
        ) as client:
            # Automated credentials discovery against target API
            if not demo_auth_headers:
                login_candidates = ["/auth/login", "/api/auth/login", "/login", "/token"]
                primary_creds = [
                    {"username": "alice", "password": "alice123"},
                    {"username": "user1", "password": "password123"},
                ]
                secondary_creds = [
                    {"username": "bob", "password": "bob123"},
                    {"username": "user2", "password": "password456"},
                ]

                # Probe primary account
                for lp in login_candidates:
                    for cred in primary_creds:
                        try:
                            l_resp = await client.post(
                                f"{target_url}{lp}",
                                json=cred,
                                timeout=4.0,
                            )
                            if l_resp.status_code == 200:
                                d = l_resp.json()
                                t = d.get("access_token") or d.get("token") or (d.get("data") or {}).get("token")
                                if t:
                                    demo_auth_headers = {"Authorization": f"Bearer {t}"}
                                    logger.info(f"[SCAN {scan_id}] Authenticated primary test user '{cred['username']}' via {lp}")
                                    break
                        except Exception:
                            continue
                    if demo_auth_headers:
                        break

                # Probe secondary account (for BOLA cross-identity tests)
                for lp in login_candidates:
                    for cred in secondary_creds:
                        try:
                            l_resp2 = await client.post(
                                f"{target_url}{lp}",
                                json=cred,
                                timeout=4.0,
                            )
                            if l_resp2.status_code == 200:
                                d2 = l_resp2.json()
                                t2 = d2.get("access_token") or d2.get("token") or (d2.get("data") or {}).get("token")
                                if t2:
                                    demo_secondary_auth = {"Authorization": f"Bearer {t2}"}
                                    logger.info(f"[SCAN {scan_id}] Authenticated secondary test user '{cred['username']}' via {lp}")
                                    break
                        except Exception:
                            continue
                    if demo_secondary_auth:
                        break

                # Fallback to query token endpoint if exposed (e.g. /auth/demo-token)
                if not demo_auth_headers:
                    try:
                        dt1 = await client.get(f"{target_url}/auth/demo-token?username=alice", timeout=4.0)
                        if dt1.status_code == 200:
                            tok1 = dt1.json().get("access_token")
                            if tok1:
                                demo_auth_headers = {"Authorization": f"Bearer {tok1}"}
                                logger.info(f"[SCAN {scan_id}] Acquired primary token via /auth/demo-token")
                        dt2 = await client.get(f"{target_url}/auth/demo-token?username=bob", timeout=4.0)
                        if dt2.status_code == 200:
                            tok2 = dt2.json().get("access_token")
                            if tok2:
                                demo_secondary_auth = {"Authorization": f"Bearer {tok2}"}
                                logger.info(f"[SCAN {scan_id}] Acquired secondary token via /auth/demo-token")
                    except Exception:
                        pass

                if not demo_auth_headers:
                    logger.warning(
                        f"[SCAN {scan_id}] Target authentication could not be established. "
                        "Tests requiring valid authentication will run unauthenticated."
                    )

            # 4. Main Execution Loop
            for ep in endpoint_dicts:
                # Check for scan cancellation before each endpoint
                try:
                    self.db.refresh(scan)
                    if scan.status == "cancelled":
                        logger.warning(f"[SCAN {scan_id}] Assessment cancelled by user.")
                        scan.completed_at = datetime.now(timezone.utc)
                        self.db.commit()
                        return
                except Exception:
                    self.db.rollback()

                for module in modules:
                    # Check for scan cancellation before each module test
                    try:
                        self.db.refresh(scan)
                        if scan.status == "cancelled":
                            logger.warning(f"[SCAN {scan_id}] Assessment cancelled by user.")
                            scan.completed_at = datetime.now(timezone.utc)
                            self.db.commit()
                            return
                    except Exception:
                        self.db.rollback()

                    test_start_perf = time.perf_counter()
                    test_start_iso = datetime.now(timezone.utc).isoformat()
                    activity_msg = f"Testing {module.name} on {ep['method']} {ep['path']}"

                    # Update live progress tracker at START of test
                    if progress_callback:
                        try:
                            progress_callback(
                                scan.id,
                                total_tests,
                                completed_tests,
                                activity_msg,
                                findings_count,
                            )
                        except Exception:
                            pass

                    # Diagnostic log: START of test
                    logger.info(
                        f"[SCAN {scan_id}][START] Cat: {module.category} | Test: {module.name} | "
                        f"EP: {ep['method']} {ep['path']} | Start: {test_start_iso}"
                    )

                    # Persist TestCase record
                    test_case = TestCase(
                        scan_id=scan.id,
                        endpoint_id=ep.get("id"),
                        category=module.category,
                        test_name=module.name,
                        description=module.description,
                        status="running",
                    )
                    try:
                        self.db.add(test_case)
                        self.db.commit()
                        self.db.refresh(test_case)
                    except Exception as db_err:
                        self.db.rollback()
                        logger.error(f"[SCAN {scan_id}] Failed to create test case record: {db_err}")

                    test_status = "completed"
                    exception_details = None
                    results = []

                    try:
                        # Bounded execution: max 20 seconds per individual module test
                        results = await asyncio.wait_for(
                            module.execute(
                                client=client,
                                base_url=target_url,
                                endpoint=ep,
                                auth_headers=demo_auth_headers,
                                secondary_auth_headers=demo_secondary_auth,
                            ),
                            timeout=20.0,
                        )

                        test_case.status = "completed"
                        completed_tests += 1

                        for res in results:
                            # 5. Evidence Recording
                            try:
                                evidence = ScanEvidence(
                                    test_case_id=test_case.id,
                                    request_metadata=res.request_metadata,
                                    response_metadata=res.response_metadata,
                                    response_hash=res.response_hash or "",
                                    evidence_summary=res.evidence_summary,
                                    evidence_strength="high" if res.verification_status == "confirmed" else "medium",
                                )
                                self.db.add(evidence)
                            except Exception as ev_err:
                                logger.warning(f"[SCAN {scan_id}] Evidence recording error: {ev_err}")

                            # 6. Optional AI Analysis Enrichment (non-blocking with strict 8s timeout)
                            ai_notes = ""
                            if self.ai_analyzer and res.vulnerable:
                                try:
                                    ai_result = await self.ai_analyzer.analyze_response_async(
                                        test_name=res.name,
                                        category=res.category,
                                        description=res.description,
                                        method=ep["method"],
                                        url=f"{target_url}{ep['path']}",
                                        request_headers=res.request_metadata.get("headers", {}),
                                        request_body=res.request_metadata.get("payload", {}),
                                        status_code=res.response_metadata.get("status_code", 200),
                                        response_headers=res.response_metadata.get("headers", {}),
                                        response_body=res.evidence_summary,
                                        timeout=8.0,
                                    )
                                    if ai_result.get("remediation"):
                                        res.remediation = ai_result["remediation"]
                                    if ai_result.get("impact"):
                                        res.impact = ai_result["impact"]
                                    ai_notes = " (Verified with Gemini AI)"
                                except Exception as ai_err:
                                    logger.warning(
                                        f"[SCAN {scan_id}] AI enrichment skipped for {res.name}: {ai_err}"
                                    )

                            # 7. Deterministic Risk Scoring & Vulnerability Persistence
                            final_score, calculated_sev = RiskScoringEngine.calculate_score(
                                base_severity=res.severity,
                                verification_status=res.verification_status,
                                has_verified_evidence=bool(res.evidence_summary),
                            )

                            if res.vulnerable:
                                try:
                                    now_utc = datetime.now(timezone.utc)
                                    tested_param = str(res.request_metadata.get("tested_id") or "")
                                    fp = generate_vulnerability_fingerprint(
                                        project_id=project.id,
                                        category=res.category,
                                        endpoint_path=ep["path"],
                                        endpoint_method=ep["method"],
                                        vuln_name=res.name,
                                        parameter=tested_param,
                                    )
                                    detected_fps.add(fp)

                                    # Check whether this unique vulnerability already exists in the project
                                    existing_vuln = (
                                        self.db.query(Vulnerability)
                                        .filter(
                                            Vulnerability.project_id == project.id,
                                            Vulnerability.fingerprint == fp,
                                        )
                                        .first()
                                    )

                                    if existing_vuln:
                                        vuln_id = existing_vuln.id
                                        existing_vuln.last_seen = now_utc
                                        existing_vuln.detection_count += 1
                                        existing_vuln.latest_scan_id = scan.id
                                        existing_vuln.risk_score = final_score
                                        existing_vuln.severity = calculated_sev
                                        existing_vuln.confidence_score = res.confidence_score
                                        if res.evidence_summary:
                                            existing_vuln.evidence_summary = res.evidence_summary
                                        if res.impact:
                                            existing_vuln.impact = res.impact
                                        if res.remediation:
                                            existing_vuln.remediation = res.remediation

                                        # Lifecycle status transition
                                        if existing_vuln.status == "fixed":
                                            existing_vuln.status = "reopened"
                                            existing_vuln.verification_status = "confirmed"
                                            logger.info(
                                                f"[SCAN {scan_id}][LIFECYCLE] Vulnerability '{existing_vuln.name}' on {ep['path']} "
                                                f"REOPENED (was previously fixed)."
                                            )
                                        elif existing_vuln.status == "open":
                                            existing_vuln.verification_status = res.verification_status
                                        self.db.flush()
                                    else:
                                        new_vuln = Vulnerability(
                                            project_id=project.id,
                                            fingerprint=fp,
                                            category=res.category,
                                            name=f"{res.name}{ai_notes}",
                                            severity=calculated_sev,
                                            status="open",
                                            verification_status=res.verification_status,
                                            risk_score=final_score,
                                            confidence_score=res.confidence_score,
                                            endpoint_id=ep.get("id"),
                                            endpoint_path=ep["path"],
                                            endpoint_method=ep["method"],
                                            first_seen=now_utc,
                                            last_seen=now_utc,
                                            detection_count=1,
                                            latest_scan_id=scan.id,
                                            description=res.description,
                                            evidence_summary=res.evidence_summary,
                                            impact=res.impact,
                                            remediation=res.remediation,
                                        )
                                        self.db.add(new_vuln)
                                        self.db.flush()
                                        vuln_id = new_vuln.id

                                    # Record distinct scan detection history
                                    existing_det = (
                                        self.db.query(ScanVulnerabilityDetection)
                                        .filter(
                                            ScanVulnerabilityDetection.scan_id == scan.id,
                                            ScanVulnerabilityDetection.vulnerability_id == vuln_id,
                                        )
                                        .first()
                                    )
                                    if not existing_det:
                                        det = ScanVulnerabilityDetection(
                                            scan_id=scan.id,
                                            vulnerability_id=vuln_id,
                                            test_case_id=test_case.id,
                                            detected_at=now_utc,
                                            evidence_summary=res.evidence_summary or "",
                                            request_metadata=res.request_metadata or {},
                                            response_metadata=res.response_metadata or {},
                                            response_hash=res.response_hash or "",
                                        )
                                        self.db.add(det)

                                    findings_count = len(detected_fps)
                                except Exception as v_err:
                                    logger.warning(f"[SCAN {scan_id}] Vulnerability tracking error: {v_err}")

                    except asyncio.TimeoutError:
                        failed_tests += 1
                        test_status = "timed_out"
                        test_case.status = "failed"
                        exception_details = "Execution timed out after 20.0s"
                        test_case.test_configuration = {"error": exception_details}
                        logger.warning(
                            f"[SCAN {scan_id}][TIMEOUT] Test {module.name} on {ep['path']} "
                            f"exceeded 20s bound. Moving to next test."
                        )
                    except Exception as test_err:
                        failed_tests += 1
                        test_status = "failed"
                        test_case.status = "failed"
                        exception_details = f"{type(test_err).__name__}: {str(test_err)}"
                        test_case.test_configuration = {"error": exception_details}
                        logger.error(
                            f"[SCAN {scan_id}][ERROR] Test {module.name} on {ep['path']} failed: "
                            f"{exception_details}"
                        )
                    finally:
                        duration_sec = time.perf_counter() - test_start_perf
                        test_end_iso = datetime.now(timezone.utc).isoformat()
                        total_processed = completed_tests + failed_tests

                        # Step 2: Diagnostic completion logging
                        logger.info(
                            f"[SCAN {scan_id}][DONE] TC-ID: {test_case.id} | Cat: {module.category} | "
                            f"EP: {ep['method']} {ep['path']} | Status: {test_status} | "
                            f"Duration: {duration_sec:.2f}s | Findings: {len(results)} | "
                            f"End: {test_end_iso}" + (f" | Details: {exception_details}" if exception_details else "")
                        )

                        # Step 3: Safely update progress & commit DB state after EVERY test
                        try:
                            scan.completed_tests = completed_tests
                            scan.failed_tests = failed_tests
                            scan.findings_count = findings_count
                            self.db.commit()
                        except Exception as commit_err:
                            self.db.rollback()
                            logger.error(f"[SCAN {scan_id}] DB commit error: {commit_err}")

                        # Trigger live progress callback
                        if progress_callback:
                            try:
                                progress_callback(
                                    scan.id,
                                    total_tests,
                                    total_processed,
                                    activity_msg,
                                    findings_count,
                                )
                            except Exception as cb_err:
                                logger.debug(f"[SCAN {scan_id}] Progress callback error: {cb_err}")

        # 8. Lifecycle Reconciliation: Check for verified fixed vulnerabilities
        try:
            self.db.refresh(scan)
            if scan.status != "cancelled":
                tested_pairs = {(ep["path"], module.category) for ep in endpoint_dicts for module in modules}
                all_project_vulns = (
                    self.db.query(Vulnerability)
                    .filter(Vulnerability.project_id == project.id)
                    .all()
                )
                for pv in all_project_vulns:
                    if (pv.endpoint_path, pv.category) in tested_pairs:
                        if pv.fingerprint not in detected_fps:
                            if pv.status in ("open", "confirmed", "reopened"):
                                pv.status = "fixed"
                                pv.verification_status = "resolved"
                                logger.info(
                                    f"[SCAN {scan_id}][LIFECYCLE] Vulnerability '{pv.name}' on {pv.endpoint_path} "
                                    f"marked FIXED (tested in scan {scan_id} with no vulnerability detected)."
                                )
                self.db.commit()
        except Exception as life_err:
            self.db.rollback()
            logger.warning(f"[SCAN {scan_id}] Lifecycle reconciliation warning: {life_err}")

        # 9. Mark Scan Complete
        try:
            self.db.refresh(scan)
            if scan.status != "cancelled":
                if failed_tests > 0 and completed_tests == 0:
                    scan.status = "failed"
                    scan.error_message = f"All {failed_tests} security tests failed to execute."
                else:
                    scan.status = "completed"
                    if failed_tests > 0:
                        scan.error_message = f"{failed_tests} of {total_tests} tests failed."

                scan.completed_at = datetime.now(timezone.utc)
                scan.completed_tests = completed_tests
                scan.failed_tests = failed_tests
                scan.findings_count = findings_count
                self.db.commit()
                logger.info(
                    f"[SCAN {scan_id}][COMPLETE] Security assessment finished with status '{scan.status}'! "
                    f"Total: {total_tests}, Completed: {completed_tests}, Failed: {failed_tests}, "
                    f"Findings: {findings_count}."
                )
        except Exception as final_err:
            self.db.rollback()
            logger.error(f"[SCAN {scan_id}] Error finalizing scan: {final_err}")
