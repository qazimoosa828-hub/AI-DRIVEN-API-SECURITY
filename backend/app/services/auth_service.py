"""Authentication service layer."""

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import hash_password, verify_password, create_access_token
from app.models.user import User
from app.schemas.auth import UserRegister, UserLogin, UserResponse, TokenResponse


class AuthService:
    """Handles user registration, login, and token issuance."""

    def __init__(self, db: Session):
        self.db = db

    def register(self, data: UserRegister) -> UserResponse:
        """Register a new user.

        Raises:
            ConflictError: If username or email already exists.
        """
        existing = (
            self.db.query(User)
            .filter((User.username == data.username) | (User.email == data.email))
            .first()
        )
        if existing:
            if existing.username == data.username:
                raise ConflictError("Username already taken")
            raise ConflictError("Email already registered")

        user = User(
            username=data.username,
            email=data.email,
            password_hash=hash_password(data.password),
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return UserResponse.model_validate(user)

    def login(self, data: UserLogin) -> TokenResponse:
        """Authenticate user and return JWT.

        Raises:
            UnauthorizedError: If credentials are invalid.
        """
        user = (
            self.db.query(User).filter(User.username == data.username).first()
        )
        if not user or not verify_password(data.password, user.password_hash):
            raise UnauthorizedError("Invalid username or password")

        access_token = create_access_token(data={"sub": user.id})
        return TokenResponse(access_token=access_token)

    def get_current_user(self, user: User) -> UserResponse:
        """Return the current user info."""
        return UserResponse.model_validate(user)
