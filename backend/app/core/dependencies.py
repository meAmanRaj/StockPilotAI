from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Validate Bearer JWT token and return the active authenticated User."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError("Missing or invalid authorization header.")

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
        workspace_id = int(payload["workspace_id"])
    except (ValueError, KeyError, TypeError) as exc:
        raise AuthenticationError("Invalid or expired authentication token.") from exc

    user = (
        db.query(User)
        .filter(User.id == user_id, User.workspace_id == workspace_id, User.is_active.is_(True))
        .first()
    )
    if user is None:
        raise AuthenticationError("User account not found or inactive.")
    return user


def require_admin(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Ensure the authenticated user has the admin role."""
    if current_user.role != UserRole.ADMIN:
        raise AuthorizationError("Administrator privileges are required for this action.")
    return current_user
