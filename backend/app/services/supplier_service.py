from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundError
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.supplier import SupplierCreate, SupplierUpdate
from app.services.activity_helper import record_activity


def create_supplier(db: Session, user: User, payload: SupplierCreate) -> Supplier:
    """Create a new supplier inside the user's workspace."""
    supplier = Supplier(
        workspace_id=user.workspace_id,
        name=payload.name.strip(),
        contact_name=payload.contact_name.strip() if payload.contact_name else None,
        email=payload.email.lower().strip() if payload.email else None,
        phone=payload.phone.strip() if payload.phone else None,
        address=payload.address.strip() if payload.address else None,
        lead_time_days=payload.lead_time_days,
        is_active=payload.is_active,
    )
    db.add(supplier)
    db.flush()

    record_activity(
        db=db,
        workspace_id=user.workspace_id,
        user_id=user.id,
        action="supplier.created",
        entity_type="supplier",
        entity_id=supplier.id,
        summary=f"Created supplier '{supplier.name}'.",
    )
    db.commit()
    db.refresh(supplier)
    return supplier


def get_supplier_or_404(db: Session, workspace_id: int, supplier_id: int) -> Supplier:
    supplier = (
        db.query(Supplier)
        .filter(Supplier.id == supplier_id, Supplier.workspace_id == workspace_id)
        .first()
    )
    if supplier is None:
        raise ResourceNotFoundError("Supplier", {"supplier_id": supplier_id})
    return supplier


def list_suppliers(
    db: Session,
    workspace_id: int,
    page: int,
    page_size: int,
    active_only: Optional[bool] = None,
) -> Tuple[list[Supplier], int]:
    """List workspace suppliers with pagination."""
    query = db.query(Supplier).filter(Supplier.workspace_id == workspace_id)
    if active_only is not None:
        query = query.filter(Supplier.is_active.is_(active_only))

    total = query.count()
    items = (
        query.order_by(Supplier.name.asc(), Supplier.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def update_supplier(db: Session, user: User, supplier_id: int, payload: SupplierUpdate) -> Supplier:
    """Update supplier details within the user's workspace."""
    supplier = get_supplier_or_404(db, user.workspace_id, supplier_id)
    updates = payload.model_dump(exclude_unset=True)

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
            if field == "email":
                value = value.lower()
        setattr(supplier, field, value)

    record_activity(
        db=db,
        workspace_id=user.workspace_id,
        user_id=user.id,
        action="supplier.updated",
        entity_type="supplier",
        entity_id=supplier.id,
        summary=f"Updated supplier '{supplier.name}'.",
        details={"updated_fields": list(updates.keys())},
    )
    db.commit()
    db.refresh(supplier)
    return supplier


def delete_supplier(db: Session, user: User, supplier_id: int) -> None:
    """Delete a supplier inside the user's workspace."""
    supplier = get_supplier_or_404(db, user.workspace_id, supplier_id)
    name = supplier.name
    db.delete(supplier)
    record_activity(
        db=db,
        workspace_id=user.workspace_id,
        user_id=user.id,
        action="supplier.deleted",
        entity_type="supplier",
        entity_id=supplier_id,
        summary=f"Deleted supplier '{name}'.",
    )
    db.commit()
