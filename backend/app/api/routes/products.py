from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.product import (
    ProductCreate,
    ProductResponse,
    ProductUpdate,
    StockAdjustmentRequest,
)
from app.services import product_service

router = APIRouter(prefix="/products", tags=["Products & Inventory"])


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a product SKU in the current workspace",
)
def create_product(
    payload: ProductCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProductResponse:
    return product_service.create_product(db, current_user, payload)


@router.get(
    "",
    response_model=PaginatedResponse[ProductResponse],
    summary="List products in the current workspace",
)
def list_products(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    category: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    low_stock_only: bool = Query(default=False),
) -> PaginatedResponse[ProductResponse]:
    items, total = product_service.list_products(
        db=db,
        workspace_id=current_user.workspace_id,
        page=page,
        page_size=page_size,
        category=category,
        search=search,
        low_stock_only=low_stock_only,
    )
    return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/low-stock",
    response_model=PaginatedResponse[ProductResponse],
    summary="List low-stock products in the current workspace",
)
def list_low_stock_products(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginatedResponse[ProductResponse]:
    items, total = product_service.list_products(
        db=db,
        workspace_id=current_user.workspace_id,
        page=page,
        page_size=page_size,
        low_stock_only=True,
    )
    return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Get a product by ID",
)
def get_product(
    product_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProductResponse:
    return product_service.get_product_or_404(db, current_user.workspace_id, product_id)


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Update product details",
)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProductResponse:
    return product_service.update_product(db, current_user, product_id, payload)


@router.post(
    "/{product_id}/adjust-stock",
    response_model=ProductResponse,
    summary="Atomically adjust product stock quantity",
)
def adjust_stock(
    product_id: int,
    payload: StockAdjustmentRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProductResponse:
    return product_service.adjust_product_stock(db, current_user, product_id, payload)


@router.delete(
    "/{product_id}",
    response_model=MessageResponse,
    summary="Delete a product (Admin only)",
)
def delete_product(
    product_id: int,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    product_service.delete_product(db, admin_user, product_id)
    return MessageResponse(message="Product deleted successfully.")
