"""JWT login endpoints for the React Native app."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.core.security import create_access_token, get_current_user
from app.database.session import get_db
from app.schemas.auth import AuthUser, LoginRequest, LoginResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["auth"])
logger = get_logger(__name__)


def _auth_user(user) -> AuthUser:
    return AuthUser(
        id=str(user.id),
        name=user.name,
        email=user.email,
        role=user.role,
    )


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    """Authenticate a security operator against the users table."""
    service = UserService(db)
    user = service.authenticate(payload.email, payload.password)
    if user is None:
        logger.info("Login failed for email=%s", payload.email.lower().strip())
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    auth_user = _auth_user(user)
    token = create_access_token(
        subject=auth_user.id,
        claims={"email": auth_user.email, "role": auth_user.role, "name": auth_user.name},
    )
    logger.info("Login success email=%s user_id=%s", auth_user.email, auth_user.id)
    return LoginResponse(token=token, refresh_token=None, user=auth_user)


@router.post("/logout")
def logout(_: dict = Depends(get_current_user)) -> dict[str, str]:
    """Client clears local token; server acknowledges logout."""
    return {"status": "ok"}


@router.get("/me", response_model=AuthUser)
def me(payload: dict = Depends(get_current_user), db: Session = Depends(get_db)) -> AuthUser:
    user_id = payload.get("sub")
    if user_id is not None:
        try:
            user = UserService(db).get_by_id(int(user_id))
            if user is not None and user.is_active:
                return _auth_user(user)
        except (TypeError, ValueError):
            pass

    return AuthUser(
        id=str(payload.get("sub") or "0"),
        name=str(payload.get("name") or "Operator"),
        email=str(payload.get("email") or ""),
        role=str(payload.get("role") or "admin"),
    )
