"""Report Pydantic schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ReportCreate(BaseModel):
    """Schema for creating a report."""

    scan_id: str = Field(..., description="Scan ID to generate report for")


class ReportResponse(BaseModel):
    """Schema for report response."""

    id: str
    scan_id: str
    user_id: str
    report_path: str
    generated_at: datetime

    model_config = {"from_attributes": True}


class ReportListResponse(BaseModel):
    """Schema for listing reports."""

    reports: list[ReportResponse]
    total: int
