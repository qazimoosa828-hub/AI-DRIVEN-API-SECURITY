"""Settings routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.dependencies.auth import get_current_user
from app.core.config import settings
from app.models.user import User
from app.schemas.settings import AppSettingsResponse, AppSettingsUpdate

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get(
    "",
    response_model=AppSettingsResponse,
    summary="Get application settings",
)
@router.get(
    "/",
    response_model=AppSettingsResponse,
    include_in_schema=False,
)
def get_settings(
    current_user: User = Depends(get_current_user),
) -> AppSettingsResponse:
    """Return non-sensitive application settings."""
    return AppSettingsResponse(
        app_env=settings.APP_ENV,
        frontend_url=settings.FRONTEND_URL,
        backend_url=settings.BACKEND_URL,
        demo_api_url=settings.DEMO_API_URL,
        gemini_model=settings.GEMINI_MODEL,
        gemini_api_key_configured=bool(settings.GEMINI_API_KEY),
    )


@router.put(
    "",
    response_model=AppSettingsResponse,
    summary="Update application settings",
)
@router.put(
    "/",
    response_model=AppSettingsResponse,
    include_in_schema=False,
)
def update_settings(
    data: AppSettingsUpdate,
    current_user: User = Depends(get_current_user),
) -> AppSettingsResponse:
    """Update mutable application settings (Gemini API key/model).

    Note: These changes are in-memory only for the current process.
    For persistence, update the .env file.
    """
    if data.gemini_api_key is not None:
        settings.GEMINI_API_KEY = data.gemini_api_key
    if data.gemini_model is not None:
        settings.GEMINI_MODEL = data.gemini_model

    return AppSettingsResponse(
        app_env=settings.APP_ENV,
        frontend_url=settings.FRONTEND_URL,
        backend_url=settings.BACKEND_URL,
        demo_api_url=settings.DEMO_API_URL,
        gemini_model=settings.GEMINI_MODEL,
        gemini_api_key_configured=bool(settings.GEMINI_API_KEY),
    )
