"""User authentication and bootstrap helpers."""

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository

logger = get_logger(__name__)


class UserService:
    """Authenticate operators and seed the default admin account."""

    def __init__(self, db: Session) -> None:
        self.repo = UserRepository(db)

    def authenticate(self, email: str, password: str) -> User | None:
        user = self.repo.get_by_email(email)
        if user is None or not user.is_active:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

    def get_by_id(self, user_id: int) -> User | None:
        return self.repo.get_by_id(user_id)

    def seed_default_admin(self) -> User | None:
        """
        Create the default admin user from env vars when no users exist.

        ADMIN_EMAIL / ADMIN_PASSWORD / ADMIN_NAME are bootstrap values only.
        """
        if self.repo.count() > 0:
            return self.repo.get_by_email(get_settings().admin_email)

        settings = get_settings()
        user = User(
            email=settings.admin_email.lower().strip(),
            password_hash=hash_password(settings.admin_password),
            name=settings.admin_name,
            role="admin",
            is_active=True,
        )
        created = self.repo.create(user)
        logger.info("Seeded default admin user email=%s", created.email)
        return created
