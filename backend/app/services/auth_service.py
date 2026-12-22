import re
import uuid
from typing import Tuple

from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole
from app.models.workspace import Workspace
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, WorkspaceUserCreate
from app.services.activity_helper import record_activity


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    base = slug or "workspace"
    return f"{base[:90]}-{uuid.uuid4().hex[:6]}"


def register_workspace_and_admin(db: Session, payload: RegisterRequest) -> AuthResponse:
    """Create a new isolated workspace and its initial admin user."""
    normalized_email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing is not None:
        raise ConflictError("An account with this email already exists.")

    workspace = Workspace(
        name=payload.workspace_name.strip(),
        slug=_slugify(payload.workspace_name),
        is_demo=False,
    )
    db.add(workspace)
    db.flush()

    user = User(
        workspace_id=workspace.id,
        email=normalized_email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db.add(user)
    db.flush()

    record_activity(
        db=db,
        workspace_id=workspace.id,
        user_id=user.id,
        action="workspace.registered",
        entity_type="workspace",
        entity_id=workspace.id,
        summary=f"Workspace '{workspace.name}' registered by {user.email}.",
    )
    db.commit()
    db.refresh(workspace)
    db.refresh(user)

    token, expires_in = create_access_token(
        subject=str(user.id),
        workspace_id=workspace.id,
        role=user.role.value,
    )
    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        user=user,
        workspace=workspace,
    )


def authenticate_user(db: Session, payload: LoginRequest) -> AuthResponse:
    """Verify credentials and return an expiring JWT access token."""
    normalized_email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == normalized_email).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise AuthenticationError("Invalid email or password.")
    if not user.is_active:
        raise AuthenticationError("User account is inactive.")

    workspace = db.query(Workspace).filter(Workspace.id == user.workspace_id).first()
    token, expires_in = create_access_token(
        subject=str(user.id),
        workspace_id=user.workspace_id,
        role=user.role.value,
    )
    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        user=user,
        workspace=workspace,
    )


def create_workspace_user(db: Session, admin_user: User, payload: WorkspaceUserCreate) -> User:
    """Create a new employee or admin inside the admin's workspace."""
    normalized_email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        workspace_id=admin_user.workspace_id,
        email=normalized_email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()

    record_activity(
        db=db,
        workspace_id=admin_user.workspace_id,
        user_id=admin_user.id,
        action="user.created",
        entity_type="user",
        entity_id=user.id,
        summary=f"Added {user.role.value} user {user.email}.",
        details={"role": user.role.value},
    )
    db.commit()
    db.refresh(user)
    return user


def list_workspace_users(
    db: Session,
    workspace_id: int,
    page: int,
    page_size: int,
) -> Tuple[list[User], int]:
    """List users belonging strictly to the given workspace."""
    query = db.query(User).filter(User.workspace_id == workspace_id)
    total = query.count()
    items = (
        query.order_by(User.created_at.desc(), User.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total
