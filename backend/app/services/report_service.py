"""Report service layer."""

import os
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ForbiddenError
from app.models.report import Report
from app.models.scan import Scan
from app.models.project import Project
from app.models.vulnerability import Vulnerability
from app.models.user import User
from app.schemas.report import ReportResponse, ReportListResponse
from app.reporting.pdf_generator import PDFReportGenerator


class ReportService:
    """Handles report operations."""

    def __init__(self, db: Session):
        self.db = db

    def generate_report(self, scan_id: str, user: User) -> ReportResponse:
        """Generate a PDF report for a completed scan."""
        scan = self.db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            raise NotFoundError("Scan not found")
        if scan.user_id != user.id:
            raise ForbiddenError("You do not own this scan")

        from app.models.detection import ScanVulnerabilityDetection
        project = self.db.query(Project).filter(Project.id == scan.project_id).first()
        vuln_rows = (
            self.db.query(Vulnerability, ScanVulnerabilityDetection)
            .join(
                ScanVulnerabilityDetection,
                Vulnerability.id == ScanVulnerabilityDetection.vulnerability_id,
            )
            .filter(ScanVulnerabilityDetection.scan_id == scan.id)
            .all()
        )

        vuln_dicts = [
            {
                "category": v.category,
                "name": v.name,
                "severity": v.severity,
                "risk_score": v.risk_score,
                "description": v.description,
                "impact": v.impact,
                "remediation": v.remediation,
                "evidence_summary": det.evidence_summary or v.evidence_summary,
                "endpoint_path": v.endpoint_path or (v.endpoint.path if v.endpoint else ""),
                "endpoint_method": v.endpoint_method or (v.endpoint.method if v.endpoint else ""),
            }
            for v, det in vuln_rows
        ]

        report_filename = f"report_{scan.id}_{int(datetime.now(timezone.utc).timestamp())}.pdf"
        report_dir = os.path.abspath("reports")
        report_path = os.path.join(report_dir, report_filename)

        PDFReportGenerator.generate_report(
            scan_data={"id": scan.id, "name": scan.name, "total_endpoints": scan.total_endpoints, "total_tests": scan.total_tests},
            project_data={"name": project.name if project else "", "base_url": project.base_url if project else ""},
            vulnerabilities=vuln_dicts,
            output_filepath=report_path,
        )

        report = Report(
            scan_id=scan.id,
            user_id=user.id,
            report_path=report_path,
            generated_at=datetime.now(timezone.utc),
        )
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)

        return ReportResponse.model_validate(report)

    def list_reports(self, user: User) -> ReportListResponse:
        """List all reports for the user."""
        reports = (
            self.db.query(Report)
            .filter(Report.user_id == user.id)
            .order_by(Report.generated_at.desc())
            .all()
        )
        return ReportListResponse(
            reports=[ReportResponse.model_validate(r) for r in reports],
            total=len(reports),
        )

    def get_report(self, report_id: str, user: User) -> ReportResponse:
        """Get a report by ID (owned by user)."""
        report = self.db.query(Report).filter(Report.id == report_id).first()
        if not report:
            raise NotFoundError("Report not found")
        if report.user_id != user.id:
            raise ForbiddenError("You do not own this report")
        return ReportResponse.model_validate(report)

    def delete_report(self, report_id: str, user: User) -> None:
        """Delete a report (owned by user)."""
        report = self.db.query(Report).filter(Report.id == report_id).first()
        if not report:
            raise NotFoundError("Report not found")
        if report.user_id != user.id:
            raise ForbiddenError("You do not own this report")
        self.db.delete(report)
        self.db.commit()
