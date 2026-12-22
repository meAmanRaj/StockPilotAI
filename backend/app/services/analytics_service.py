from collections import defaultdict
from decimal import Decimal
from typing import Tuple

from sqlalchemy.orm import Session, joinedload

from app.models.activity_log import ActivityLog
from app.models.product import Product
from app.models.purchase_order import PurchaseOrder, PurchaseOrderStatus
from app.models.supplier import Supplier
from app.schemas.analytics import (
    CategoryBreakdownItem,
    DashboardStatsResponse,
    RecommendationsResponse,
    ReplenishmentRecommendation,
)


def get_replenishment_recommendations(db: Session, workspace_id: int) -> RecommendationsResponse:
    """Compute advisory replenishment recommendations for low-stock products without placing orders."""
    low_stock_products = (
        db.query(Product)
        .options(joinedload(Product.default_supplier))
        .filter(
            Product.workspace_id == workspace_id,
            Product.quantity <= Product.reorder_threshold,
        )
        .order_by(Product.quantity.asc(), Product.id.asc())
        .all()
    )

    recommendations: list[ReplenishmentRecommendation] = []
    total_estimated_cost = Decimal("0.00")

    for product in low_stock_products:
        target = max(product.target_stock_level, product.reorder_threshold * 2, 1)
        recommended_qty = max(target - product.quantity, 1)
        estimated_cost = (Decimal(recommended_qty) * product.unit_price).quantize(Decimal("0.01"))
        total_estimated_cost += estimated_cost

        if product.quantity == 0:
            urgency = "critical"
        elif product.quantity <= max(product.reorder_threshold // 2, 1):
            urgency = "high"
        else:
            urgency = "medium"

        recommendations.append(
            ReplenishmentRecommendation(
                product_id=product.id,
                sku=product.sku,
                product_name=product.name,
                category=product.category,
                current_quantity=product.quantity,
                reorder_threshold=product.reorder_threshold,
                target_stock_level=product.target_stock_level,
                recommended_order_quantity=recommended_qty,
                estimated_cost=estimated_cost,
                urgency=urgency,
                suggested_supplier_id=product.default_supplier_id,
                suggested_supplier_name=(
                    product.default_supplier.name if product.default_supplier else None
                ),
                auto_ordered=False,
            )
        )

    return RecommendationsResponse(
        advisory_notice=(
            "Advisory recommendations only. StockPilot AI does not automatically place real purchase orders."
        ),
        total_recommendations=len(recommendations),
        total_estimated_cost=total_estimated_cost,
        recommendations=recommendations,
    )


def get_dashboard_stats(db: Session, workspace_id: int) -> DashboardStatsResponse:
    """Compute workspace-scoped inventory and purchase order KPIs."""
    products = db.query(Product).filter(Product.workspace_id == workspace_id).all()
    suppliers_count = db.query(Supplier).filter(Supplier.workspace_id == workspace_id).count()
    orders = db.query(PurchaseOrder).filter(PurchaseOrder.workspace_id == workspace_id).all()

    total_units = 0
    total_value = Decimal("0.00")
    low_stock_count = 0
    out_of_stock_count = 0
    category_map: dict[str, dict] = defaultdict(
        lambda: {"product_count": 0, "total_units": 0, "total_value": Decimal("0.00")}
    )

    for p in products:
        total_units += p.quantity
        value = (Decimal(p.quantity) * p.unit_price).quantize(Decimal("0.01"))
        total_value += value
        if p.quantity <= p.reorder_threshold:
            low_stock_count += 1
        if p.quantity == 0:
            out_of_stock_count += 1

        cat = category_map[p.category]
        cat["product_count"] += 1
        cat["total_units"] += p.quantity
        cat["total_value"] += value

    pending_count = sum(1 for o in orders if o.status == PurchaseOrderStatus.PENDING_APPROVAL)
    approved_count = sum(1 for o in orders if o.status == PurchaseOrderStatus.APPROVED)
    received_orders = [o for o in orders if o.status == PurchaseOrderStatus.RECEIVED]
    received_spend = sum((o.total_amount for o in received_orders), Decimal("0.00"))

    breakdown = [
        CategoryBreakdownItem(
            category=cat_name,
            product_count=data["product_count"],
            total_units=data["total_units"],
            total_value=data["total_value"],
        )
        for cat_name, data in sorted(category_map.items())
    ]

    return DashboardStatsResponse(
        total_products=len(products),
        total_inventory_units=total_units,
        total_inventory_value=total_value,
        low_stock_count=low_stock_count,
        out_of_stock_count=out_of_stock_count,
        total_suppliers=suppliers_count,
        pending_orders_count=pending_count,
        approved_orders_count=approved_count,
        received_orders_count=len(received_orders),
        received_orders_spend=received_spend,
        category_breakdown=breakdown,
    )


def list_activity_logs(
    db: Session,
    workspace_id: int,
    page: int,
    page_size: int,
) -> Tuple[list[ActivityLog], int]:
    """List workspace activity logs ordered newest first."""
    query = db.query(ActivityLog).filter(ActivityLog.workspace_id == workspace_id)
    total = query.count()
    items = (
        query.order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total
