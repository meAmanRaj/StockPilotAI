from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.purchase_order import PurchaseOrderStatus


class PurchaseOrderItemCreate(BaseModel):
    """Line item when creating a purchase request."""

    product_id: int = Field(..., gt=0)
    quantity_ordered: int = Field(..., gt=0)
    unit_cost: Optional[Decimal] = Field(default=None, ge=0, max_digits=12, decimal_places=2)


class PurchaseOrderCreate(BaseModel):
    """Create a new purchase request in pending_approval status."""

    supplier_id: int = Field(..., gt=0)
    notes: Optional[str] = Field(default=None, max_length=1000)
    items: List[PurchaseOrderItemCreate] = Field(..., min_length=1)


class PurchaseOrderDecisionRequest(BaseModel):
    """Optional notes when approving or rejecting a purchase order."""

    notes: Optional[str] = Field(default=None, max_length=1000)


class PurchaseOrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    purchase_order_id: int
    product_id: int
    quantity_ordered: int
    quantity_received: int
    unit_cost: Decimal
    line_total: Decimal


class PurchaseOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    supplier_id: int
    order_number: str
    status: PurchaseOrderStatus
    notes: Optional[str]
    total_amount: Decimal
    requested_by_id: int
    approved_by_id: Optional[int]
    approved_at: Optional[datetime]
    received_by_id: Optional[int]
    received_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    items: List[PurchaseOrderItemResponse]
