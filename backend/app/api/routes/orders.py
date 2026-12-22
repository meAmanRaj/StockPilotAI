from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.db.session import get_db
from app.models.purchase_order import PurchaseOrderStatus
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.purchase_order import (
    PurchaseOrderCreate,
    PurchaseOrderDecisionRequest,
    PurchaseOrderResponse,
)
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["Purchase Orders"])


@router.post(
    "",
    response_model=PurchaseOrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a purchase request (pending_approval)",
)
def create_order(
    payload: PurchaseOrderCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> PurchaseOrderResponse:
    return order_service.create_purchase_order(db, current_user, payload)


@router.get(
    "",
    response_model=PaginatedResponse[PurchaseOrderResponse],
    summary="List purchase orders in the current workspace",
)
def list_orders(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: Optional[PurchaseOrderStatus] = Query(default=None, alias="status"),
) -> PaginatedResponse[PurchaseOrderResponse]:
    items, total = order_service.list_purchase_orders(
        db=db,
        workspace_id=current_user.workspace_id,
        page=page,
        page_size=page_size,
        status_filter=status_filter,
    )
    return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/{order_id}",
    response_model=PurchaseOrderResponse,
    summary="Get a purchase order by ID",
)
def get_order(
    order_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> PurchaseOrderResponse:
    return order_service.get_purchase_order_or_404(db, current_user.workspace_id, order_id)


@router.post(
    "/{order_id}/approve",
    response_model=PurchaseOrderResponse,
    summary="Approve a pending purchase request (Admin only)",
)
def approve_order(
    order_id: int,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    payload: Optional[PurchaseOrderDecisionRequest] = None,
) -> PurchaseOrderResponse:
    notes = payload.notes if payload else None
    return order_service.approve_purchase_order(db, admin_user, order_id, notes)


@router.post(
    "/{order_id}/reject",
    response_model=PurchaseOrderResponse,
    summary="Reject a pending purchase request (Admin only)",
)
def reject_order(
    order_id: int,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    payload: Optional[PurchaseOrderDecisionRequest] = None,
) -> PurchaseOrderResponse:
    notes = payload.notes if payload else None
    return order_service.reject_purchase_order(db, admin_user, order_id, notes)


@router.post(
    "/{order_id}/receive",
    response_model=PurchaseOrderResponse,
    summary="Receive an approved purchase order and atomically update inventory",
)
def receive_order(
    order_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> PurchaseOrderResponse:
    return order_service.receive_purchase_order(db, current_user, order_id)
