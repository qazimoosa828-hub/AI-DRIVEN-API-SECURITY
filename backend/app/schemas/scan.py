"""Scan Pydantic schemas."""

from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field


class ScanConfigurationCreate(BaseModel):
    """Schema for creating a scan configuration."""

    authorization_confirmed: bool = Field(default=False)
    approved_hosts: list[str] = Field(default_factory=list)
    selected_categories: list[str] = Field(default_factory=list)
    request_limit: int = Field(default=1000, ge=1, le=100000)
    rate_limit: int = Field(default=10, ge=1, le=1000)
    timeout: int = Field(default=30, ge=1, le=300)


class ScanConfigurationResponse(BaseModel):
    """Schema for scan configuration response."""

    id: str
    project_id: str
    authorization_confirmed: bool
    approved_hosts: list[str]
    selected_categories: list[str]
    request_limit: int
    rate_limit: int
    timeout: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ScanCreate(BaseModel):
    """Schema for creating a scan."""

    project_id: str = Field(..., description="Project to scan")
    name: Optional[str] = Field(default="", max_length=200, description="Scan name")
    authorization_confirmed: bool = Field(default=True)
    selected_categories: list[str] = Field(default_factory=list)


class ScanUpdate(BaseModel):
    """Schema for updating a scan."""

    status: Optional[str] = Field(None, max_length=20)
    completed_tests: Optional[int] = None
    failed_tests: Optional[int] = None
    findings_count: Optional[int] = None
    error_message: Optional[str] = None


class ScanResponse(BaseModel):
    """Schema for scan response."""

    id: str
    project_id: str
    user_id: str
    name: str
    status: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    total_endpoints: int
    total_tests: int
    completed_tests: int
    failed_tests: int
    findings_count: int
    error_message: Optional[str]

    model_config = {"from_attributes": True}


class ScanListResponse(BaseModel):
    """Schema for listing scans."""

    scans: list[ScanResponse]
    total: int


class TestCaseResponse(BaseModel):
    """Schema for test case response."""

    id: str
    scan_id: str
    endpoint_id: Optional[str] = None
    category: str
    test_name: str
    description: Optional[str]
    test_configuration: Optional[dict[str, Any]]
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class EvidenceResponse(BaseModel):
    """Schema for scan evidence response."""

    id: str
    test_case_id: str
    request_metadata: Optional[dict[str, Any]]
    response_metadata: Optional[dict[str, Any]]
    response_hash: Optional[str]
    evidence_summary: Optional[str]
    evidence_strength: str
    created_at: datetime

    model_config = {"from_attributes": True}
