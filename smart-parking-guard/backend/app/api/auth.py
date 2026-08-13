"""JWT login endpoints for the React Native app."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import create_access_token, get_current_user
from app.schemas.auth import AuthUser, LoginRequest, LoginResponse

router = APIRouter(prefix="/auth", tags=["auth"])
logger = get_logger(__name__)


def _demo_user() -> AuthUser:
    settings = get_settings()
    return AuthUser(
        id="admin-1",
        name=settings.admin_name,
        email=settings.admin_email,
        role="admin",
    )


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    """
    Authenticate a security operator.

    Demo credentials come from ADMIN_EMAIL / ADMIN_PASSWORD env vars.
    """
    settings = get_settings()
    email = payload.email.lower().strip()
    if email != settings.admin_email.lower() or payload.password != settings.admin_password:
        logger.info("Login failed for email=%s", email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    user = _demo_user()
    token = create_access_token(
        subject=user.id,
        claims={"email": user.email, "role": user.role, "name": user.name},
    )
    logger.info("Login success email=%s", email)
    return LoginResponse(token=token, refresh_token=None, user=user)


@router.post("/logout")
def logout(_: dict = Depends(get_current_user)) -> dict[str, str]:
    """Client clears local token; server acknowledges logout."""
    return {"status": "ok"}


@router.get("/me", response_model=AuthUser)
def me(payload: dict = Depends(get_current_user)) -> AuthUser:
    settings = get_settings()
    return AuthUser(
        id=str(payload.get("sub") or "admin-1"),
        name=str(payload.get("name") or settings.admin_name),
        email=str(payload.get("email") or settings.admin_email),
        role=str(payload.get("role") or "admin"),
    )
