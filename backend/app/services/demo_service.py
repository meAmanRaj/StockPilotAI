from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.activity_log import ActivityLog
from app.models.product import Product
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem, PurchaseOrderStatus
from app.models.supplier import Supplier
from app.models.user import User, UserRole
from app.models.workspace import Workspace
from app.schemas.demo import DemoSeedResponse
from app.services.activity_helper import record_activity

DEMO_WORKSPACE_SLUG = "stockpilot-demo-workspace"
DEMO_WORKSPACE_NAME = "StockPilot Demo Fulfillment"
DEMO_ADMIN_EMAIL = "demo.admin@stockpilot.example"
DEMO_EMPLOYEE_EMAIL = "demo.staff@stockpilot.example"
DEMO_PASSWORD = "DemoPassword123!"


def seed_demo_workspace(db: Session) -> DemoSeedResponse:
    """Create or return an isolated demo workspace populated with synthetic inventory data."""
    existing_ws = db.query(Workspace).filter(Workspace.slug == DEMO_WORKSPACE_SLUG).first()
    if existing_ws is not None:
        return DemoSeedResponse(
            workspace_id=existing_ws.id,
            workspace_name=existing_ws.name,
            workspace_slug=existing_ws.slug,
            admin_email=DEMO_ADMIN_EMAIL,
            employee_email=DEMO_EMPLOYEE_EMAIL,
            demo_password=DEMO_PASSWORD,
            suppliers_created=db.query(Supplier).filter(Supplier.workspace_id == existing_ws.id).count(),
            products_created=db.query(Product).filter(Product.workspace_id == existing_ws.id).count(),
            purchase_orders_created=db.query(PurchaseOrder).filter(PurchaseOrder.workspace_id == existing_ws.id).count(),
            activity_logs_created=db.query(ActivityLog).filter(ActivityLog.workspace_id == existing_ws.id).count(),
            already_seeded=True,
        )

    workspace = Workspace(
        name=DEMO_WORKSPACE_NAME,
        slug=DEMO_WORKSPACE_SLUG,
        is_demo=True,
    )
    db.add(workspace)
    db.flush()

    admin = User(
        workspace_id=workspace.id,
        email=DEMO_ADMIN_EMAIL,
        full_name="Alex Rivera (Demo Admin)",
        hashed_password=hash_password(DEMO_PASSWORD),
        role=UserRole.ADMIN,
        is_active=True,
    )
    employee = User(
        workspace_id=workspace.id,
        email=DEMO_EMPLOYEE_EMAIL,
        full_name="Samira Patel (Demo Staff)",
        hashed_password=hash_password(DEMO_PASSWORD),
        role=UserRole.EMPLOYEE,
        is_active=True,
    )
    db.add_all([admin, employee])
    db.flush()

    suppliers = [
        Supplier(
            workspace_id=workspace.id,
            name="Apex Electronics Supply",
            contact_name="Marcus Chen",
            email="orders@apexelectronics.example",
            phone="+1-555-0101",
            address="1200 Tech Park Blvd, Austin, TX",
            lead_time_days=4,
            is_active=True,
        ),
        Supplier(
            workspace_id=workspace.id,
            name="Nordic Ergonomics Co.",
            contact_name="Freja Lindqvist",
            email="supply@nordicergo.example",
            phone="+1-555-0142",
            address="450 Harbor Way, Seattle, WA",
            lead_time_days=7,
            is_active=True,
        ),
        Supplier(
            workspace_id=workspace.id,
            name="PackRight Logistics Materials",
            contact_name="Devon Brooks",
            email="sales@packright.example",
            phone="+1-555-0188",
            address="88 Freight Ave, Chicago, IL",
            lead_time_days=2,
            is_active=True,
        ),
    ]
    db.add_all(suppliers)
    db.flush()

    products = [
        Product(
            workspace_id=workspace.id,
            default_supplier_id=suppliers[0].id,
            sku="ELEC-USB-C-HUB",
            name="7-in-1 USB-C Docking Hub",
            description="Aluminum multi-port USB-C hub with HDMI and PD.",
            category="Electronics",
            quantity=42,
            unit_price=Decimal("49.99"),
            reorder_threshold=15,
            target_stock_level=50,
        ),
        Product(
            workspace_id=workspace.id,
            default_supplier_id=suppliers[0].id,
            sku="ELEC-MECH-KB",
            name="Wireless Mechanical Keyboard",
            description="Hot-swappable tactile mechanical keyboard.",
            category="Electronics",
            quantity=5,
            unit_price=Decimal("89.00"),
            reorder_threshold=12,
            target_stock_level=36,
        ),
        Product(
            workspace_id=workspace.id,
            default_supplier_id=suppliers[0].id,
            sku="ELEC-4K-WEBCAM",
            name="4K Studio Conference Webcam",
            description="Autofocus UHD webcam with dual microphones.",
            category="Electronics",
            quantity=0,
            unit_price=Decimal("129.50"),
            reorder_threshold=8,
            target_stock_level=24,
        ),
        Product(
            workspace_id=workspace.id,
            default_supplier_id=suppliers[1].id,
            sku="ERGO-STAND-PRO",
            name="Adjustable Aluminum Laptop Stand",
            description="Foldable ventilated riser for 13-16 inch laptops.",
            category="Office Ergonomics",
            quantity=28,
            unit_price=Decimal("39.00"),
            reorder_threshold=10,
            target_stock_level=40,
        ),
        Product(
            workspace_id=workspace.id,
            default_supplier_id=suppliers[1].id,
            sku="ERGO-CHAIR-LUM",
            name="Ergonomic Mesh Task Chair",
            description="Breathable lumbar-support office chair.",
            category="Office Ergonomics",
            quantity=4,
            unit_price=Decimal("249.00"),
            reorder_threshold=6,
            target_stock_level=18,
        ),
        Product(
            workspace_id=workspace.id,
            default_supplier_id=suppliers[2].id,
            sku="PACK-BOX-MED",
            name="Corrugated Shipping Box (12x10x8)",
            description="Heavy-duty 32 ECT corrugated cartons (bundle).",
            category="Packaging",
            quantity=120,
            unit_price=Decimal("1.85"),
            reorder_threshold=40,
            target_stock_level=200,
        ),
        Product(
            workspace_id=workspace.id,
            default_supplier_id=suppliers[2].id,
            sku="PACK-TAPE-48MM",
            name="Reinforced Packing Tape Roll",
            description="48mm x 100m water-activated kraft tape.",
            category="Packaging",
            quantity=9,
            unit_price=Decimal("4.50"),
            reorder_threshold=20,
            target_stock_level=80,
        ),
    ]
    db.add_all(products)
    db.flush()

    now = datetime.now(timezone.utc)

    # 1. Pending approval purchase request
    po_pending = PurchaseOrder(
        workspace_id=workspace.id,
        supplier_id=suppliers[0].id,
        order_number="PO-DEMO-0001",
        status=PurchaseOrderStatus.PENDING_APPROVAL,
        notes="Urgent restock for out-of-stock webcams and low keyboards.",
        total_amount=Decimal("2418.00"),
        requested_by_id=employee.id,
    )
    db.add(po_pending)
    db.flush()
    db.add_all(
        [
            PurchaseOrderItem(
                workspace_id=workspace.id,
                purchase_order_id=po_pending.id,
                product_id=products[2].id,
                quantity_ordered=12,
                quantity_received=0,
                unit_cost=Decimal("129.50"),
                line_total=Decimal("1554.00"),
            ),
            PurchaseOrderItem(
                workspace_id=workspace.id,
                purchase_order_id=po_pending.id,
                product_id=products[1].id,
                quantity_ordered=10,
                quantity_received=0,
                unit_cost=Decimal("86.40"),
                line_total=Decimal("864.00"),
            ),
        ]
    )

    # 2. Approved order awaiting receiving
    po_approved = PurchaseOrder(
        workspace_id=workspace.id,
        supplier_id=suppliers[2].id,
        order_number="PO-DEMO-0002",
        status=PurchaseOrderStatus.APPROVED,
        notes="Approved tape replenishment.",
        total_amount=Decimal("225.00"),
        requested_by_id=employee.id,
        approved_by_id=admin.id,
        approved_at=now,
    )
    db.add(po_approved)
    db.flush()
    db.add(
        PurchaseOrderItem(
            workspace_id=workspace.id,
            purchase_order_id=po_approved.id,
            product_id=products[6].id,
            quantity_ordered=50,
            quantity_received=0,
            unit_cost=Decimal("4.50"),
            line_total=Decimal("225.00"),
        )
    )

    # 3. Received historical order
    po_received = PurchaseOrder(
        workspace_id=workspace.id,
        supplier_id=suppliers[1].id,
        order_number="PO-DEMO-0003",
        status=PurchaseOrderStatus.RECEIVED,
        notes="Initial Q4 ergonomics stock.",
        total_amount=Decimal("780.00"),
        requested_by_id=employee.id,
        approved_by_id=admin.id,
        approved_at=now,
        received_by_id=employee.id,
        received_at=now,
    )
    db.add(po_received)
    db.flush()
    db.add(
        PurchaseOrderItem(
            workspace_id=workspace.id,
            purchase_order_id=po_received.id,
            product_id=products[3].id,
            quantity_ordered=20,
            quantity_received=20,
            unit_cost=Decimal("39.00"),
            line_total=Decimal("780.00"),
        )
    )

    record_activity(
        db=db,
        workspace_id=workspace.id,
        user_id=admin.id,
        action="demo.seeded",
        entity_type="workspace",
        entity_id=workspace.id,
        summary="Initialized isolated demo workspace with synthetic suppliers, products, and orders.",
    )
    record_activity(
        db=db,
        workspace_id=workspace.id,
        user_id=employee.id,
        action="order.requested",
        entity_type="purchase_order",
        entity_id=po_pending.id,
        summary="Created purchase request PO-DEMO-0001 for Apex Electronics Supply.",
    )
    record_activity(
        db=db,
        workspace_id=workspace.id,
        user_id=admin.id,
        action="order.received",
        entity_type="purchase_order",
        entity_id=po_received.id,
        summary="Received purchase order PO-DEMO-0003 (+20 ERGO-STAND-PRO).",
    )

    db.commit()

    return DemoSeedResponse(
        workspace_id=workspace.id,
        workspace_name=workspace.name,
        workspace_slug=workspace.slug,
        admin_email=DEMO_ADMIN_EMAIL,
        employee_email=DEMO_EMPLOYEE_EMAIL,
        demo_password=DEMO_PASSWORD,
        suppliers_created=len(suppliers),
        products_created=len(products),
        purchase_orders_created=3,
        activity_logs_created=3,
        already_seeded=False,
    )
