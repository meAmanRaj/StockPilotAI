from typing import TYPE_CHECKING, List

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.activity_log import ActivityLog
    from app.models.product import Product
    from app.models.purchase_order import PurchaseOrder
    from app.models.supplier import Supplier
    from app.models.user import User


class Workspace(TimestampMixin, Base):
    """Isolated tenant workspace owning users, products, suppliers, orders, and logs."""

    __tablename__ = "workspaces"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    users: Mapped[List["User"]] = relationship(back_populates="workspace", cascade="all, delete-orphan")
    suppliers: Mapped[List["Supplier"]] = relationship(back_populates="workspace", cascade="all, delete-orphan")
    products: Mapped[List["Product"]] = relationship(back_populates="workspace", cascade="all, delete-orphan")
    purchase_orders: Mapped[List["PurchaseOrder"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
    activity_logs: Mapped[List["ActivityLog"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
