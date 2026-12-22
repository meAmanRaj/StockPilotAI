from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.supplier import SupplierCreate, SupplierResponse, SupplierUpdate
from app.services import supplier_service

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


@router.post(
    "",
    response_model=SupplierResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a supplier in the current workspace",
)
def create_supplier(
    payload: SupplierCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> SupplierResponse:
    return supplier_service.create_supplier(db, current_user, payload)


@router.get(
    "",
    response_model=PaginatedResponse[SupplierResponse],
    summary="List suppliers in the current workspace",
)
def list_suppliers(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    active_only: Optional[bool] = Query(default=None),
) -> PaginatedResponse[SupplierResponse]:
    items, total = supplier_service.list_suppliers(
        db=db,
        workspace_id=current_user.workspace_id,
        page=page,
        page_size=page_size,
        active_only=active_only,
    )
    return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/{supplier_id}",
    response_model=SupplierResponse,
    summary="Get a supplier by ID",
)
def get_supplier(
    supplier_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> SupplierResponse:
    return supplier_service.get_supplier_or_404(db, current_user.workspace_id, supplier_id)


@router.patch(
    "/{supplier_id}",
    response_model=SupplierResponse,
    summary="Update supplier details",
)
def update_supplier(
    supplier_id: int,
    payload: SupplierUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> SupplierResponse:
    return supplier_service.update_supplier(db, current_user, supplier_id, payload)


@router.delete(
    "/{supplier_id}",
    response_model=MessageResponse,
    summary="Delete a supplier (Admin only)",
)
def delete_supplier(
    supplier_id: int,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    supplier_service.delete_supplier(db, admin_user, supplier_id)
    return MessageResponse(message="Supplier deleted successfully.")
