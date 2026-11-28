"""Report routes."""

import os
from fastapi import APIRouter, Depends, status, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.report import ReportResponse, ReportListResponse, ReportCreate
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.post(
    "",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a report",
)
@router.post(
    "/",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def generate_report(
    data: ReportCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportResponse:
    """Generate a PDF report for a completed scan."""
    service = ReportService(db)
    return service.generate_report(data.scan_id, current_user)


@router.get(
    "",
    response_model=ReportListResponse,
    summary="List reports",
)
@router.get(
    "/",
    response_model=ReportListResponse,
    include_in_schema=False,
)
def list_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportListResponse:
    """List all generated reports for the authenticated user."""
    service = ReportService(db)
    return service.list_reports(current_user)


@router.get(
    "/{report_id}",
    response_model=ReportResponse,
    summary="Get a report",
)
def get_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportResponse:
    """Get details of a specific report."""
    service = ReportService(db)
    return service.get_report(report_id, current_user)


@router.get(
    "/{report_id}/download",
    summary="Download PDF report",
)
def download_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download the generated PDF report."""
    service = ReportService(db)
    report = service.get_report(report_id, current_user)

    if not os.path.exists(report.report_path):
        raise HTTPException(status_code=404, detail="Report file not found on disk")

    filename = os.path.basename(report.report_path)
    return FileResponse(
        path=report.report_path,
        filename=filename,
        media_type="application/pdf",
    )


@router.delete(
    "/{report_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a report",
)
def delete_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a report."""
    service = ReportService(db)
    service.delete_report(report_id, current_user)
