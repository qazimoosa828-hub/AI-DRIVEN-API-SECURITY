"""Vulnerability routes."""

from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.vulnerability import (
    VulnerabilityUpdate,
    VulnerabilityResponse,
    VulnerabilityListResponse,
    VulnerabilitySummary,
)
from app.services.vulnerability_service import VulnerabilityService

router = APIRouter(prefix="/vulnerabilities", tags=["Vulnerabilities"])


@router.get(
    "",
    response_model=VulnerabilityListResponse,
    summary="List vulnerabilities",
)
@router.get(
    "/",
    response_model=VulnerabilityListResponse,
    include_in_schema=False,
)
def list_vulnerabilities(
    project_id: Optional[str] = Query(None),
    scan_id: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VulnerabilityListResponse:
    """List vulnerabilities with optional filters."""
    service = VulnerabilityService(db)
    return service.list_vulnerabilities(
        current_user, project_id=project_id, scan_id=scan_id, severity=severity, status=status
    )


@router.get(
    "/summary",
    response_model=VulnerabilitySummary,
    summary="Get vulnerability summary",
)
def get_summary(
    project_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VulnerabilitySummary:
    """Get a severity-based summary of vulnerabilities."""
    service = VulnerabilityService(db)
    return service.get_summary(current_user, project_id=project_id)


@router.get(
    "/{vulnerability_id}",
    response_model=VulnerabilityResponse,
    summary="Get a vulnerability",
)
def get_vulnerability(
    vulnerability_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VulnerabilityResponse:
    """Get details of a specific vulnerability."""
    service = VulnerabilityService(db)
    return service.get_vulnerability(vulnerability_id, current_user)


@router.put(
    "/{vulnerability_id}",
    response_model=VulnerabilityResponse,
    summary="Update a vulnerability",
)
@router.patch(
    "/{vulnerability_id}",
    response_model=VulnerabilityResponse,
    summary="Update a vulnerability (patch)",
)
def update_vulnerability(
    vulnerability_id: str,
    data: VulnerabilityUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VulnerabilityResponse:
    """Update a vulnerability (e.g., status, verification_status)."""
    service = VulnerabilityService(db)
    return service.update_vulnerability(vulnerability_id, data, current_user)
