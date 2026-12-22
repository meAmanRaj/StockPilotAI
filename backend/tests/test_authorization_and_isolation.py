from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_workspace


def test_employee_cannot_perform_admin_actions(client: TestClient) -> None:
    admin_auth = register_workspace(client, "Alpha Corp", "Alpha Admin", "admin@alpha.example")
    admin_hdrs = auth_headers(admin_auth["access_token"])

    emp_res = client.post(
        "/api/v1/auth/users",
        headers=admin_hdrs,
        json={
            "full_name": "Alpha Employee",
            "email": "emp@alpha.example",
            "password": "EmpPassword123!",
            "role": "employee",
        },
    )
    assert emp_res.status_code == 201

    emp_login = client.post(
        "/api/v1/auth/login",
        json={"email": "emp@alpha.example", "password": "EmpPassword123!"},
    )
    emp_hdrs = auth_headers(emp_login.json()["access_token"])

    # Employee cannot create or list workspace users
    assert (
        client.post(
            "/api/v1/auth/users",
            headers=emp_hdrs,
            json={
                "full_name": "Another",
                "email": "another@alpha.example",
                "password": "Password123!",
                "role": "employee",
            },
        ).status_code
        == 403
    )
    assert client.get("/api/v1/auth/users", headers=emp_hdrs).status_code == 403

    # Admin creates a product and supplier; employee cannot delete them
    prod = client.post(
        "/api/v1/products",
        headers=admin_hdrs,
        json={
            "sku": "ALP-001",
            "name": "Scanner",
            "category": "Hardware",
            "quantity": 10,
            "unit_price": "99.00",
            "reorder_threshold": 3,
            "target_stock_level": 20,
        },
    ).json()
    sup = client.post(
        "/api/v1/suppliers",
        headers=admin_hdrs,
        json={"name": "Alpha Supplier"},
    ).json()

    assert client.delete(f"/api/v1/products/{prod['id']}", headers=emp_hdrs).status_code == 403
    assert client.delete(f"/api/v1/suppliers/{sup['id']}", headers=emp_hdrs).status_code == 403


def test_cross_workspace_isolation(client: TestClient) -> None:
    ws_a = register_workspace(client, "Workspace A", "Admin A", "a@ws.example")
    ws_b = register_workspace(client, "Workspace B", "Admin B", "b@ws.example")
    hdrs_a = auth_headers(ws_a["access_token"])
    hdrs_b = auth_headers(ws_b["access_token"])

    sup_a = client.post("/api/v1/suppliers", headers=hdrs_a, json={"name": "Secret Supplier A"}).json()
    prod_a = client.post(
        "/api/v1/products",
        headers=hdrs_a,
        json={
            "sku": "SECRET-SKU",
            "name": "Secret Item A",
            "category": "Confidential",
            "quantity": 25,
            "unit_price": "50.00",
            "reorder_threshold": 5,
            "target_stock_level": 30,
            "default_supplier_id": sup_a["id"],
        },
    ).json()
    order_a = client.post(
        "/api/v1/orders",
        headers=hdrs_a,
        json={
            "supplier_id": sup_a["id"],
            "items": [{"product_id": prod_a["id"], "quantity_ordered": 5}],
        },
    ).json()

    # Workspace B cannot see Workspace A's products, suppliers, or orders in lists
    assert client.get("/api/v1/products", headers=hdrs_b).json()["total"] == 0
    assert client.get("/api/v1/suppliers", headers=hdrs_b).json()["total"] == 0
    assert client.get("/api/v1/orders", headers=hdrs_b).json()["total"] == 0

    # Workspace B cannot read, update, adjust stock, delete, or approve Workspace A's resources
    assert client.get(f"/api/v1/products/{prod_a['id']}", headers=hdrs_b).status_code == 404
    assert client.patch(
        f"/api/v1/products/{prod_a['id']}", headers=hdrs_b, json={"name": "Hijacked"}
    ).status_code == 404
    assert client.post(
        f"/api/v1/products/{prod_a['id']}/adjust-stock",
        headers=hdrs_b,
        json={"delta": -1, "reason": "Tamper"},
    ).status_code == 404
    assert client.delete(f"/api/v1/products/{prod_a['id']}", headers=hdrs_b).status_code == 404
    assert client.get(f"/api/v1/suppliers/{sup_a['id']}", headers=hdrs_b).status_code == 404
    assert client.get(f"/api/v1/orders/{order_a['id']}", headers=hdrs_b).status_code == 404
    assert client.post(f"/api/v1/orders/{order_a['id']}/approve", headers=hdrs_b).status_code == 404
