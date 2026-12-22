from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_workspace


def test_purchase_order_request_approval_and_receiving_workflow(client: TestClient) -> None:
    admin_auth = register_workspace(client, "Order WS", "Admin", "admin@order.example")
    admin_hdrs = auth_headers(admin_auth["access_token"])

    # Create employee user
    client.post(
        "/api/v1/auth/users",
        headers=admin_hdrs,
        json={
            "full_name": "Warehouse Staff",
            "email": "staff@order.example",
            "password": "StaffPassword123!",
            "role": "employee",
        },
    )
    emp_login = client.post(
        "/api/v1/auth/login",
        json={"email": "staff@order.example", "password": "StaffPassword123!"},
    )
    emp_hdrs = auth_headers(emp_login.json()["access_token"])

    sup = client.post(
        "/api/v1/suppliers", headers=admin_hdrs, json={"name": "FastShip Supply"}
    ).json()
    prod = client.post(
        "/api/v1/products",
        headers=admin_hdrs,
        json={
            "sku": "ORD-ITEM-1",
            "name": "Barcode Scanner",
            "category": "Hardware",
            "quantity": 5,
            "unit_price": "100.00",
            "reorder_threshold": 10,
            "target_stock_level": 30,
            "default_supplier_id": sup["id"],
        },
    ).json()

    # Employee creates a purchase request -> pending_approval
    po_res = client.post(
        "/api/v1/orders",
        headers=emp_hdrs,
        json={
            "supplier_id": sup["id"],
            "notes": "Restock scanners",
            "items": [{"product_id": prod["id"], "quantity_ordered": 15}],
        },
    )
    assert po_res.status_code == 201
    po = po_res.json()
    assert po["status"] == "pending_approval"
    assert po["total_amount"] == "1500.00"

    # Employee cannot approve or reject
    assert client.post(f"/api/v1/orders/{po['id']}/approve", headers=emp_hdrs).status_code == 403
    assert client.post(f"/api/v1/orders/{po['id']}/reject", headers=emp_hdrs).status_code == 403

    # Cannot receive before approval
    assert client.post(f"/api/v1/orders/{po['id']}/receive", headers=emp_hdrs).status_code == 409

    # Admin approves order
    approve_res = client.post(
        f"/api/v1/orders/{po['id']}/approve",
        headers=admin_hdrs,
        json={"notes": "Approved for Q1 restock"},
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "approved"

    # Employee receives approved order -> atomically increments product stock (5 + 15 = 20)
    receive_res = client.post(f"/api/v1/orders/{po['id']}/receive", headers=emp_hdrs)
    assert receive_res.status_code == 200
    assert receive_res.json()["status"] == "received"
    assert receive_res.json()["items"][0]["quantity_received"] == 15

    updated_prod = client.get(f"/api/v1/products/{prod['id']}", headers=admin_hdrs).json()
    assert updated_prod["quantity"] == 20
    assert updated_prod["is_low_stock"] is False

    # Receiving twice is blocked
    assert client.post(f"/api/v1/orders/{po['id']}/receive", headers=emp_hdrs).status_code == 409
