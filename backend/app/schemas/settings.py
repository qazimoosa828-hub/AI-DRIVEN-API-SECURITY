"""Settings Pydantic schemas."""

from typing import Optional
from pydantic import BaseModel, Field


class AppSettingsResponse(BaseModel):
    """Schema for application settings (non-sensitive)."""

    app_env: str
    frontend_url: str
    backend_url: str
    demo_api_url: str
    gemini_model: str
    gemini_api_key_configured: bool


class AppSettingsUpdate(BaseModel):
    """Schema for updating application settings."""

    gemini_api_key: Optional[str] = Field(None, description="Gemini API key")
    gemini_model: Optional[str] = Field(None, max_length=100, description="Gemini model name")
