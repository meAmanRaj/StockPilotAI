from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.supplier import Supplier
    from app.models.workspace import Workspace


class Product(TimestampMixin, Base):
    """Inventory SKU tracked inside a workspace."""

    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("workspace_id", "sku", name="uq_products_workspace_sku"),
        CheckConstraint("quantity >= 0", name="ck_products_quantity_non_negative"),
        CheckConstraint("unit_price >= 0", name="ck_products_unit_price_non_negative"),
        CheckConstraint("reorder_threshold >= 0", name="ck_products_reorder_threshold_non_negative"),
        Index("ix_products_workspace_category", "workspace_id", "category"),
        Index("ix_products_workspace_quantity", "workspace_id", "quantity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    default_supplier_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("suppliers.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    sku: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    reorder_threshold: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    target_stock_level: Mapped[int] = mapped_column(Integer, default=30, nullable=False)

    workspace: Mapped["Workspace"] = relationship(back_populates="products")
    default_supplier: Mapped[Optional["Supplier"]] = relationship(back_populates="products")

    @property
    def is_low_stock(self) -> bool:
        """Return True when current quantity is at or below the reorder threshold."""
        return self.quantity <= self.reorder_threshold
