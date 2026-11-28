"""Scan service layer."""

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ForbiddenError, BadRequestError
from app.models.scan import Scan
from app.models.project import Project
from app.models.user import User
from app.schemas.scan import ScanCreate, ScanResponse, ScanListResponse
from app.workers.scan_worker import run_scan_in_background, ScanProgressTracker


class ScanService:
    """Handles scan CRUD operations and background execution."""

    def __init__(self, db: Session):
        self.db = db

    def create_scan(self, data: ScanCreate, user: User) -> ScanResponse:
        """Create a new scan for a project owned by the user and launch assessment."""
        project = self.db.query(Project).filter(Project.id == data.project_id).first()
        if not project:
            raise NotFoundError("Project not found")
        if project.user_id != user.id:
            raise ForbiddenError("You do not own this project")

        endpoint_count = len(project.endpoints) if project.endpoints else 0

        scan = Scan(
            project_id=data.project_id,
            user_id=user.id,
            name=data.name or f"Scan - {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}",
            status="pending",
            total_endpoints=endpoint_count,
            selected_categories=data.selected_categories or [],
        )
        self.db.add(scan)
        self.db.commit()
        self.db.refresh(scan)

        # Trigger background execution
        run_scan_in_background(scan.id)

        return ScanResponse.model_validate(scan)

    def get_scan(self, scan_id: str, user: User) -> ScanResponse:
        """Get a scan by ID (owned by user)."""
        scan = self.db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            raise NotFoundError("Scan not found")
        if scan.user_id != user.id:
            raise ForbiddenError("You do not own this scan")
        return ScanResponse.model_validate(scan)

    def cancel_scan(self, scan_id: str, user: User) -> ScanResponse:
        """Cancel an in-progress scan."""
        scan = self.db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            raise NotFoundError("Scan not found")
        if scan.user_id != user.id:
            raise ForbiddenError("You do not own this scan")

        ScanProgressTracker.cancel_scan(scan_id, self.db)
        self.db.refresh(scan)
        return ScanResponse.model_validate(scan)

    def get_progress(self, scan_id: str, user: User) -> dict:
        """Get live progress details for a scan."""
        scan = self.db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            raise NotFoundError("Scan not found")
        if scan.user_id != user.id:
            raise ForbiddenError("You do not own this scan")

        return ScanProgressTracker.get_progress(scan_id, self.db)

    def list_scans(self, user: User, project_id: str | None = None) -> ScanListResponse:
        """List scans for the user, optionally filtered by project."""
        query = self.db.query(Scan).filter(Scan.user_id == user.id)
        if project_id:
            query = query.filter(Scan.project_id == project_id)
        scans = query.order_by(Scan.started_at.desc().nullslast()).all()
        return ScanListResponse(
            scans=[ScanResponse.model_validate(s) for s in scans],
            total=len(scans),
        )

    def delete_scan(self, scan_id: str, user: User) -> None:
        """Delete a scan (owned by user) with cascade."""
        scan = self.db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            raise NotFoundError("Scan not found")
        if scan.user_id != user.id:
            raise ForbiddenError("You do not own this scan")
        self.db.delete(scan)
        self.db.commit()
