from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class ReplenishmentRecommendation(BaseModel):
    """Advisory replenishment recommendation (never places an automatic order)."""

    product_id: int
    sku: str
    product_name: str
    category: str
    current_quantity: int
    reorder_threshold: int
    target_stock_level: int
    recommended_order_quantity: int
    estimated_cost: Decimal
    urgency: str
    suggested_supplier_id: Optional[int] = None
    suggested_supplier_name: Optional[str] = None
    auto_ordered: bool = False


class RecommendationsResponse(BaseModel):
    advisory_notice: str
    total_recommendations: int
    total_estimated_cost: Decimal
    recommendations: List[ReplenishmentRecommendation]


class CategoryBreakdownItem(BaseModel):
    category: str
    product_count: int
    total_units: int
    total_value: Decimal


class DashboardStatsResponse(BaseModel):
    total_products: int
    total_inventory_units: int
    total_inventory_value: Decimal
    low_stock_count: int
    out_of_stock_count: int
    total_suppliers: int
    pending_orders_count: int
    approved_orders_count: int
    received_orders_count: int
    received_orders_spend: Decimal
    category_breakdown: List[CategoryBreakdownItem]


class ActivityLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    user_id: Optional[int]
    action: str
    entity_type: str
    entity_id: Optional[int]
    summary: str
    details: Optional[Dict[str, Any]]
    created_at: datetime
