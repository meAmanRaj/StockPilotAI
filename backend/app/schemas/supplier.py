from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SupplierCreate(BaseModel):
    """Payload to create a supplier."""

    name: str = Field(..., min_length=2, max_length=150)
    contact_name: Optional[str] = Field(default=None, max_length=120)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=50)
    address: Optional[str] = Field(default=None, max_length=500)
    lead_time_days: int = Field(default=3, ge=0, le=365)
    is_active: bool = True


class SupplierUpdate(BaseModel):
    """Payload to update a supplier."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    contact_name: Optional[str] = Field(default=None, max_length=120)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=50)
    address: Optional[str] = Field(default=None, max_length=500)
    lead_time_days: Optional[int] = Field(default=None, ge=0, le=365)
    is_active: Optional[bool] = None


class SupplierResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    name: str
    contact_name: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    address: Optional[str]
    lead_time_days: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
