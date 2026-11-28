"""Authentication routes supporting both JSON and Form payloads."""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import UserRegister, UserLogin, UserResponse, TokenResponse
from app.services.auth_service import AuthService
from app.core.exceptions import BadRequestError

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def register(data: UserRegister, db: Session = Depends(get_db)) -> UserResponse:
    """Create a new user account with Argon2 hashed password."""
    service = AuthService(db)
    return service.register(data)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and get JWT token",
)
async def login(request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate with username/password (JSON or Form) and receive a JWT access token."""
    content_type = request.headers.get("content-type", "")
    service = AuthService(db)

    if "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
        form = await request.form()
        username = form.get("username")
        password = form.get("password")
        if not username or not password:
            raise BadRequestError("Username and password required")
        data = UserLogin(username=str(username), password=str(password))
    else:
        body = await request.json()
        data = UserLogin(**body)

    return service.login(data)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user info",
)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the currently authenticated user's information."""
    return UserResponse.model_validate(current_user)
