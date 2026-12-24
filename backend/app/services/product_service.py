from typing import Optional, Tuple

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ResourceNotFoundError, ValidationAppError
from app.models.product import Product
from app.models.purchase_order import PurchaseOrderItem
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.product import ProductCreate, ProductUpdate, StockAdjustmentRequest
from app.services.activity_helper import record_activity


def _validate_supplier_in_workspace(db: Session, workspace_id: int, supplier_id: Optional[int]) -> None:
    if supplier_id is None:
        return
    supplier = (
        db.query(Supplier)
        .filter(Supplier.id == supplier_id, Supplier.workspace_id == workspace_id)
        .first()
    )
    if supplier is None:
        raise ResourceNotFoundError("Supplier", {"supplier_id": supplier_id})


def create_product(db: Session, user: User, payload: ProductCreate) -> Product:
    """Create a product SKU inside the user's workspace."""
    sku_clean = payload.sku.strip().upper()
    duplicate = (
        db.query(Product)
        .filter(Product.workspace_id == user.workspace_id, Product.sku == sku_clean)
        .first()
    )
    if duplicate is not None:
        raise ConflictError(f"Product with SKU '{sku_clean}' already exists in this workspace.")

    _validate_supplier_in_workspace(db, user.workspace_id, payload.default_supplier_id)

    product = Product(
        workspace_id=user.workspace_id,
        default_supplier_id=payload.default_supplier_id,
        sku=sku_clean,
        name=payload.name.strip(),
        description=payload.description,
        category=payload.category.strip(),
        quantity=payload.quantity,
        unit_price=payload.unit_price,
        reorder_threshold=payload.reorder_threshold,
        target_stock_level=payload.target_stock_level,
    )
    db.add(product)
    db.flush()

    record_activity(
        db=db,
        workspace_id=user.workspace_id,
        user_id=user.id,
        action="product.created",
        entity_type="product",
        entity_id=product.id,
        summary=f"Created product {product.sku} ({product.name}) with quantity {product.quantity}.",
        details={"sku": product.sku, "quantity": product.quantity},
    )
    db.commit()
    db.refresh(product)
    return product


def get_product_or_404(db: Session, workspace_id: int, product_id: int) -> Product:
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.workspace_id == workspace_id)
        .first()
    )
    if product is None:
        raise ResourceNotFoundError("Product", {"product_id": product_id})
    return product


def list_products(
    db: Session,
    workspace_id: int,
    page: int,
    page_size: int,
    category: Optional[str] = None,
    search: Optional[str] = None,
    low_stock_only: bool = False,
) -> Tuple[list[Product], int]:
    """List workspace products with filtering and pagination."""
    query = db.query(Product).filter(Product.workspace_id == workspace_id)

    if category:
        query = query.filter(Product.category == category.strip())
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(or_(Product.name.ilike(term), Product.sku.ilike(term)))
    if low_stock_only:
        query = query.filter(Product.quantity <= Product.reorder_threshold)

    total = query.count()
    items = (
        query.order_by(Product.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def update_product(db: Session, user: User, product_id: int, payload: ProductUpdate) -> Product:
    """Update product attributes within the user's workspace."""
    product = get_product_or_404(db, user.workspace_id, product_id)
    updates = payload.model_dump(exclude_unset=True)

    if "sku" in updates and updates["sku"] is not None:
        new_sku = updates["sku"].strip().upper()
        if new_sku != product.sku:
            duplicate = (
                db.query(Product)
                .filter(
                    Product.workspace_id == user.workspace_id,
                    Product.sku == new_sku,
                    Product.id != product.id,
                )
                .first()
            )
            if duplicate is not None:
                raise ConflictError(f"Product with SKU '{new_sku}' already exists in this workspace.")
        updates["sku"] = new_sku

    if "default_supplier_id" in updates:
        _validate_supplier_in_workspace(db, user.workspace_id, updates["default_supplier_id"])

    for field, value in updates.items():
        if isinstance(value, str) and field in {"name", "category"}:
            value = value.strip()
        setattr(product, field, value)

    record_activity(
        db=db,
        workspace_id=user.workspace_id,
        user_id=user.id,
        action="product.updated",
        entity_type="product",
        entity_id=product.id,
        summary=f"Updated product {product.sku}.",
        details={"updated_fields": list(updates.keys())},
    )
    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, user: User, product_id: int) -> None:
    """Delete a product inside the user's workspace if not referenced by purchase orders."""
    product = get_product_or_404(db, user.workspace_id, product_id)
    sku = product.sku

    referenced_item = (
        db.query(PurchaseOrderItem.id)
        .filter(
            PurchaseOrderItem.workspace_id == user.workspace_id,
            PurchaseOrderItem.product_id == product.id,
        )
        .first()
    )
    if referenced_item is not None:
        raise ConflictError(
            f"Cannot delete product '{sku}' because it is referenced by existing purchase orders.",
            {"product_id": product_id, "sku": sku},
        )

    try:
        db.delete(product)
        record_activity(
            db=db,
            workspace_id=user.workspace_id,
            user_id=user.id,
            action="product.deleted",
            entity_type="product",
            entity_id=product_id,
            summary=f"Deleted product {sku}.",
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            f"Cannot delete product '{sku}' because it is referenced by other records.",
            {"product_id": product_id, "sku": sku},
        ) from exc
    except Exception:
        db.rollback()
        raise


def adjust_product_stock(
    db: Session,
    user: User,
    product_id: int,
    payload: StockAdjustmentRequest,
) -> Product:
    """Atomically adjust product stock inside a database transaction with row-level locking."""
    try:
        product = (
            db.query(Product)
            .filter(Product.id == product_id, Product.workspace_id == user.workspace_id)
            .with_for_update(of=Product)
            .first()
        )
        if product is None:
            raise ResourceNotFoundError("Product", {"product_id": product_id})

        new_quantity = product.quantity + payload.delta
        if new_quantity < 0:
            raise ValidationAppError(
                code="INSUFFICIENT_STOCK",
                message=(
                    f"Cannot deduct {abs(payload.delta)} units from {product.sku}; "
                    f"only {product.quantity} units available."
                ),
                details={"current_quantity": product.quantity, "requested_delta": payload.delta},
            )

        previous_quantity = product.quantity
        product.quantity = new_quantity

        record_activity(
            db=db,
            workspace_id=user.workspace_id,
            user_id=user.id,
            action="inventory.adjusted",
            entity_type="product",
            entity_id=product.id,
            summary=(
                f"Adjusted stock for {product.sku}: {previous_quantity} -> {new_quantity} "
                f"({payload.delta:+d}). Reason: {payload.reason}"
            ),
            details={
                "sku": product.sku,
                "previous_quantity": previous_quantity,
                "new_quantity": new_quantity,
                "delta": payload.delta,
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(product)
        return product
    except Exception:
        db.rollback()
        raise
