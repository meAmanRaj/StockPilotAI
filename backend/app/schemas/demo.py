from pydantic import BaseModel


class DemoSeedResponse(BaseModel):
    """Details of the isolated demo workspace and seeded sample data."""

    workspace_id: int
    workspace_name: str
    workspace_slug: str
    admin_email: str
    employee_email: str
    demo_password: str
    suppliers_created: int
    products_created: int
    purchase_orders_created: int
    activity_logs_created: int
    already_seeded: bool
