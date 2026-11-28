"""Endpoint Pydantic schemas."""

from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field


class EndpointCreate(BaseModel):
    """Schema for creating an API endpoint."""

    path: str = Field(..., min_length=1, max_length=500)
    method: str = Field(..., min_length=1, max_length=10, description="HTTP method (GET, POST, etc.)")
    description: Optional[str] = Field(default="", max_length=2000)
    parameters: Optional[dict[str, Any]] = Field(default_factory=dict)
    request_schema: Optional[dict[str, Any]] = Field(default_factory=dict)
    response_schema: Optional[dict[str, Any]] = Field(default_factory=dict)
    authentication_required: bool = Field(default=False)


class EndpointUpdate(BaseModel):
    """Schema for updating an API endpoint."""

    path: Optional[str] = Field(None, min_length=1, max_length=500)
    method: Optional[str] = Field(None, min_length=1, max_length=10)
    description: Optional[str] = Field(None, max_length=2000)
    parameters: Optional[dict[str, Any]] = None
    request_schema: Optional[dict[str, Any]] = None
    response_schema: Optional[dict[str, Any]] = None
    authentication_required: Optional[bool] = None


class EndpointResponse(BaseModel):
    """Schema for endpoint response."""

    id: str
    project_id: str
    path: str
    method: str
    description: Optional[str]
    parameters: Optional[dict[str, Any]]
    request_schema: Optional[dict[str, Any]]
    response_schema: Optional[dict[str, Any]]
    authentication_required: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class EndpointListResponse(BaseModel):
    """Schema for listing endpoints."""

    endpoints: list[EndpointResponse]
    total: int
