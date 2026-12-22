from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    UserResponse,
    WorkspaceUserCreate,
)
from app.schemas.common import PaginatedResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication & Users"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new workspace and admin account",
)
def register(
    payload: RegisterRequest,
    db: Annotated[Session, Depends(get_db)],
) -> AuthResponse:
    return auth_service.register_workspace_and_admin(db, payload)


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Authenticate and receive an expiring JWT token",
)
def login(
    payload: LoginRequest,
    db: Annotated[Session, Depends(get_db)],
) -> AuthResponse:
    return auth_service.authenticate_user(db, payload)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently authenticated user",
)
def get_me(current_user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    return current_user


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user in the current workspace (Admin only)",
)
def create_user(
    payload: WorkspaceUserCreate,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> UserResponse:
    return auth_service.create_workspace_user(db, admin_user, payload)


@router.get(
    "/users",
    response_model=PaginatedResponse[UserResponse],
    summary="List users in the current workspace (Admin only)",
)
def list_users(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginatedResponse[UserResponse]:
    items, total = auth_service.list_workspace_users(db, admin_user.workspace_id, page, page_size)
    return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)
