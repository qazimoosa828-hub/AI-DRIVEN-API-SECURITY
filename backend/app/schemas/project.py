"""Project Pydantic schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from app.core.url_utils import validate_and_normalize_url


class ProjectCreate(BaseModel):
    """Schema for creating a project."""

    name: str = Field(..., min_length=1, max_length=200, description="Project name")
    description: Optional[str] = Field(default="", max_length=2000, description="Project description")
    base_url: str = Field(..., min_length=1, max_length=500, description="Base URL of the target API")
    specification_path: Optional[str] = Field(default="", max_length=500, description="Path to OpenAPI spec")

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        try:
            return validate_and_normalize_url(v)
        except Exception as e:
            raise ValueError(str(e))


class ProjectUpdate(BaseModel):
    """Schema for updating a project."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    base_url: Optional[str] = Field(None, min_length=1, max_length=500)
    specification_path: Optional[str] = Field(None, max_length=500)

    @field_validator("base_url")
    @classmethod
    def validate_base_url_update(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        try:
            return validate_and_normalize_url(v)
        except Exception as e:
            raise ValueError(str(e))


class ProjectResponse(BaseModel):
    """Schema for project response."""

    id: str
    user_id: str
    name: str
    description: Optional[str]
    base_url: str
    specification_path: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    """Schema for listing projects."""

    projects: list[ProjectResponse]
    total: int
