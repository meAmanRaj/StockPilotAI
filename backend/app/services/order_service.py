import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Tuple

from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.exceptions import ConflictError, ResourceNotFoundError, ValidationAppError
from app.models.product import Product
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem, PurchaseOrderStatus
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.purchase_order import PurchaseOrderCreate
from app.services.activity_helper import record_activity


def _generate_order_number() -> str:
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"PO-{date_part}-{uuid.uuid4().hex[:6].upper()}"


def create_purchase_order(db: Session, user: User, payload: PurchaseOrderCreate) -> PurchaseOrder:
    """Create a purchase request in pending_approval status."""
    supplier = (
        db.query(Supplier)
        .filter(Supplier.id == payload.supplier_id, Supplier.workspace_id == user.workspace_id)
        .first()
    )
    if supplier is None:
        raise ResourceNotFoundError("Supplier", {"supplier_id": payload.supplier_id})

    product_ids = [item.product_id for item in payload.items]
    if len(product_ids) != len(set(product_ids)):
        raise ValidationAppError(
            code="DUPLICATE_ORDER_ITEMS",
            message="Duplicate product_id entries are not allowed in a single purchase order.",
        )

    products = (
        db.query(Product)
        .filter(Product.workspace_id == user.workspace_id, Product.id.in_(product_ids))
        .all()
    )
    products_by_id = {p.id: p for p in products}
    missing_ids = [pid for pid in product_ids if pid not in products_by_id]
    if missing_ids:
        raise ResourceNotFoundError("Product", {"missing_product_ids": missing_ids})

    order = PurchaseOrder(
        workspace_id=user.workspace_id,
        supplier_id=supplier.id,
        order_number=_generate_order_number(),
        status=PurchaseOrderStatus.PENDING_APPROVAL,
        notes=payload.notes,
        total_amount=Decimal("0.00"),
        requested_by_id=user.id,
    )
    db.add(order)
    db.flush()

    total_amount = Decimal("0.00")
    for item_in in payload.items:
        product = products_by_id[item_in.product_id]
        unit_cost = item_in.unit_cost if item_in.unit_cost is not None else product.unit_price
        line_total = (Decimal(item_in.quantity_ordered) * unit_cost).quantize(Decimal("0.01"))
        total_amount += line_total

        db.add(
            PurchaseOrderItem(
                workspace_id=user.workspace_id,
                purchase_order_id=order.id,
                product_id=product.id,
                quantity_ordered=item_in.quantity_ordered,
                quantity_received=0,
                unit_cost=unit_cost,
                line_total=line_total,
            )
        )

    order.total_amount = total_amount
    record_activity(
        db=db,
        workspace_id=user.workspace_id,
        user_id=user.id,
        action="order.requested",
        entity_type="purchase_order",
        entity_id=order.id,
        summary=f"Created purchase request {order.order_number} for supplier '{supplier.name}'.",
        details={"order_number": order.order_number, "total_amount": str(total_amount)},
    )
    db.commit()
    return get_purchase_order_or_404(db, user.workspace_id, order.id)


def get_purchase_order_or_404(db: Session, workspace_id: int, order_id: int) -> PurchaseOrder:
    order = (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.items))
        .filter(PurchaseOrder.id == order_id, PurchaseOrder.workspace_id == workspace_id)
        .first()
    )
    if order is None:
        raise ResourceNotFoundError("PurchaseOrder", {"order_id": order_id})
    return order


def list_purchase_orders(
    db: Session,
    workspace_id: int,
    page: int,
    page_size: int,
    status_filter: Optional[PurchaseOrderStatus] = None,
) -> Tuple[list[PurchaseOrder], int]:
    """List workspace purchase orders with optional status filter and pagination."""
    query = db.query(PurchaseOrder).filter(PurchaseOrder.workspace_id == workspace_id)
    if status_filter is not None:
        query = query.filter(PurchaseOrder.status == status_filter)

    total = query.count()
    items = (
        query.options(joinedload(PurchaseOrder.items))
        .order_by(PurchaseOrder.created_at.desc(), PurchaseOrder.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def approve_purchase_order(
    db: Session,
    admin_user: User,
    order_id: int,
    notes: Optional[str] = None,
) -> PurchaseOrder:
    """Admin-only approval of a pending purchase request."""
    order = get_purchase_order_or_404(db, admin_user.workspace_id, order_id)
    if order.status != PurchaseOrderStatus.PENDING_APPROVAL:
        raise ConflictError(
            f"Only pending_approval orders can be approved (current status: {order.status.value})."
        )

    order.status = PurchaseOrderStatus.APPROVED
    order.approved_by_id = admin_user.id
    order.approved_at = datetime.now(timezone.utc)
    if notes:
        order.notes = f"{order.notes}\n[Approval]: {notes}".strip() if order.notes else notes

    record_activity(
        db=db,
        workspace_id=admin_user.workspace_id,
        user_id=admin_user.id,
        action="order.approved",
        entity_type="purchase_order",
        entity_id=order.id,
        summary=f"Approved purchase order {order.order_number}.",
        details={"order_number": order.order_number},
    )
    db.commit()
    return get_purchase_order_or_404(db, admin_user.workspace_id, order.id)


def reject_purchase_order(
    db: Session,
    admin_user: User,
    order_id: int,
    notes: Optional[str] = None,
) -> PurchaseOrder:
    """Admin-only rejection of a pending purchase request."""
    order = get_purchase_order_or_404(db, admin_user.workspace_id, order_id)
    if order.status != PurchaseOrderStatus.PENDING_APPROVAL:
        raise ConflictError(
            f"Only pending_approval orders can be rejected (current status: {order.status.value})."
        )

    order.status = PurchaseOrderStatus.REJECTED
    order.approved_by_id = admin_user.id
    order.approved_at = datetime.now(timezone.utc)
    if notes:
        order.notes = f"{order.notes}\n[Rejection]: {notes}".strip() if order.notes else notes

    record_activity(
        db=db,
        workspace_id=admin_user.workspace_id,
        user_id=admin_user.id,
        action="order.rejected",
        entity_type="purchase_order",
        entity_id=order.id,
        summary=f"Rejected purchase order {order.order_number}.",
        details={"order_number": order.order_number, "reason": notes},
    )
    db.commit()
    return get_purchase_order_or_404(db, admin_user.workspace_id, order.id)


def receive_purchase_order(db: Session, user: User, order_id: int) -> PurchaseOrder:
    """Atomically receive an approved purchase order and increment product stock."""
    try:
        order = (
            db.query(PurchaseOrder)
            .options(selectinload(PurchaseOrder.items))
            .filter(PurchaseOrder.id == order_id, PurchaseOrder.workspace_id == user.workspace_id)
            .with_for_update(of=PurchaseOrder)
            .first()
        )
        if order is None:
            raise ResourceNotFoundError("PurchaseOrder", {"order_id": order_id})

        if order.status != PurchaseOrderStatus.APPROVED:
            raise ConflictError(
                f"Only approved orders can be received (current status: {order.status.value})."
            )

        product_ids = sorted({item.product_id for item in order.items})
        locked_products = (
            db.query(Product)
            .filter(Product.workspace_id == user.workspace_id, Product.id.in_(product_ids))
            .order_by(Product.id.asc())
            .with_for_update(of=Product)
            .all()
        )
        products_by_id = {p.id: p for p in locked_products}

        received_summary = []
        for item in order.items:
            product = products_by_id.get(item.product_id)
            if product is None:
                raise ResourceNotFoundError("Product", {"product_id": item.product_id})
            product.quantity += item.quantity_ordered
            item.quantity_received = item.quantity_ordered
            received_summary.append(
                {"sku": product.sku, "added": item.quantity_ordered, "new_quantity": product.quantity}
            )

        order.status = PurchaseOrderStatus.RECEIVED
        order.received_by_id = user.id
        order.received_at = datetime.now(timezone.utc)

        record_activity(
            db=db,
            workspace_id=user.workspace_id,
            user_id=user.id,
            action="order.received",
            entity_type="purchase_order",
            entity_id=order.id,
            summary=f"Received purchase order {order.order_number} and updated inventory.",
            details={"order_number": order.order_number, "items": received_summary},
        )
        db.commit()
        return get_purchase_order_or_404(db, user.workspace_id, order.id)
    except Exception:
        db.rollback()
        raise
