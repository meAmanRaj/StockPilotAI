from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProductCreate(BaseModel):
    """Payload to create a new product SKU."""

    sku: str = Field(..., min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(..., min_length=1, max_length=160)
    description: Optional[str] = Field(default=None, max_length=2000)
    category: str = Field(..., min_length=1, max_length=100)
    quantity: int = Field(default=0, ge=0)
    unit_price: Decimal = Field(..., ge=0, max_digits=12, decimal_places=2)
    reorder_threshold: int = Field(default=10, ge=0)
    target_stock_level: int = Field(default=30, ge=1)
    default_supplier_id: Optional[int] = Field(default=None, gt=0)


class ProductUpdate(BaseModel):
    """Payload to update product metadata (stock changes use adjust-stock or receiving)."""

    sku: Optional[str] = Field(default=None, min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    description: Optional[str] = Field(default=None, max_length=2000)
    category: Optional[str] = Field(default=None, min_length=1, max_length=100)
    unit_price: Optional[Decimal] = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    reorder_threshold: Optional[int] = Field(default=None, ge=0)
    target_stock_level: Optional[int] = Field(default=None, ge=1)
    default_supplier_id: Optional[int] = Field(default=None, gt=0)


class StockAdjustmentRequest(BaseModel):
    """Atomic stock delta adjustment request."""

    delta: int = Field(..., description="Positive to add stock, negative to deduct stock.")
    reason: str = Field(..., min_length=2, max_length=255)

    @field_validator("delta")
    @classmethod
    def delta_non_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("Stock adjustment delta must be non-zero.")
        return value


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    default_supplier_id: Optional[int]
    sku: str
    name: str
    description: Optional[str]
    category: str
    quantity: int
    unit_price: Decimal
    reorder_threshold: int
    target_stock_level: int
    is_low_stock: bool
    created_at: datetime
    updated_at: datetime
