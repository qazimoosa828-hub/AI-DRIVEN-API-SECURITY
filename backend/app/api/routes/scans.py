"""Scan routes."""

from typing import Optional, Any
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.scan import ScanCreate, ScanResponse, ScanListResponse
from app.services.scan_service import ScanService

router = APIRouter(prefix="/scans", tags=["Scans"])


@router.get(
    "",
    response_model=ScanListResponse,
    summary="List scans",
)
@router.get(
    "/",
    response_model=ScanListResponse,
    include_in_schema=False,
)
def list_scans(
    project_id: Optional[str] = Query(None, description="Filter by project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanListResponse:
    """List all scans for the authenticated user, optionally filtered by project."""
    service = ScanService(db)
    return service.list_scans(current_user, project_id=project_id)


@router.post(
    "",
    response_model=ScanResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a scan",
)
@router.post(
    "/",
    response_model=ScanResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def create_scan(
    data: ScanCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanResponse:
    """Create a new scan for a project and initiate background testing."""
    service = ScanService(db)
    return service.create_scan(data, current_user)


@router.get(
    "/{scan_id}",
    response_model=ScanResponse,
    summary="Get a scan",
)
def get_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanResponse:
    """Get details of a specific scan."""
    service = ScanService(db)
    return service.get_scan(scan_id, current_user)


@router.post(
    "/{scan_id}/cancel",
    response_model=ScanResponse,
    summary="Cancel a scan",
)
def cancel_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanResponse:
    """Cancel an active security scan."""
    service = ScanService(db)
    return service.cancel_scan(scan_id, current_user)


@router.get(
    "/{scan_id}/progress",
    summary="Get scan progress",
)
def get_scan_progress(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Retrieve live progress metrics and current testing activity."""
    service = ScanService(db)
    return service.get_progress(scan_id, current_user)


@router.delete(
    "/{scan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a scan",
)
def delete_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a scan and all its data."""
    service = ScanService(db)
    service.delete_scan(scan_id, current_user)
