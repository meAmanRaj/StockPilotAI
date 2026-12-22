from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_workspace


def test_recommendations_dashboard_and_activity_logs(client: TestClient) -> None:
    auth = register_workspace(client, "Analytics WS", "Admin", "analytics@ws.example")
    hdrs = auth_headers(auth["access_token"])

    sup = client.post("/api/v1/suppliers", headers=hdrs, json={"name": "SupplyCo"}).json()
    client.post(
        "/api/v1/products",
        headers=hdrs,
        json={
            "sku": "LOW-001",
            "name": "Thermal Label Roll",
            "category": "Packaging",
            "quantity": 0,
            "unit_price": "10.00",
            "reorder_threshold": 10,
            "target_stock_level": 40,
            "default_supplier_id": sup["id"],
        },
    )
    client.post(
        "/api/v1/products",
        headers=hdrs,
        json={
            "sku": "OK-001",
            "name": "Pallet Wrap",
            "category": "Packaging",
            "quantity": 50,
            "unit_price": "20.00",
            "reorder_threshold": 10,
            "target_stock_level": 60,
        },
    )

    recs = client.get("/api/v1/analytics/recommendations", headers=hdrs)
    assert recs.status_code == 200
    rec_data = recs.json()
    assert rec_data["total_recommendations"] == 1
    assert rec_data["recommendations"][0]["sku"] == "LOW-001"
    assert rec_data["recommendations"][0]["urgency"] == "critical"
    assert rec_data["recommendations"][0]["recommended_order_quantity"] == 40
    assert rec_data["recommendations"][0]["auto_ordered"] is False

    # Verify no purchase order was automatically placed
    assert client.get("/api/v1/orders", headers=hdrs).json()["total"] == 0

    dash = client.get("/api/v1/analytics/dashboard", headers=hdrs)
    assert dash.status_code == 200
    dash_data = dash.json()
    assert dash_data["total_products"] == 2
    assert dash_data["low_stock_count"] == 1
    assert dash_data["out_of_stock_count"] == 1
    assert dash_data["total_inventory_value"] == "1000.00"

    logs = client.get("/api/v1/analytics/activity-logs", headers=hdrs)
    assert logs.status_code == 200
    assert logs.json()["total"] >= 3


def test_demo_seed_isolated_from_user_workspace(client: TestClient) -> None:
    user_auth = register_workspace(client, "Real Production WS", "Real Admin", "real@ws.example")
    real_hdrs = auth_headers(user_auth["access_token"])

    seed_res = client.post("/api/v1/demo/seed")
    assert seed_res.status_code == 201
    seed_data = seed_res.json()
    assert seed_data["already_seeded"] is False
    assert seed_data["products_created"] == 7
    assert seed_data["suppliers_created"] == 3
    assert seed_data["purchase_orders_created"] == 3

    # Real user's workspace remains completely empty
    assert client.get("/api/v1/products", headers=real_hdrs).json()["total"] == 0

    # Demo admin can log in and inspect seeded data
    demo_login = client.post(
        "/api/v1/auth/login",
        json={"email": seed_data["admin_email"], "password": seed_data["demo_password"]},
    )
    assert demo_login.status_code == 200
    demo_hdrs = auth_headers(demo_login.json()["access_token"])
    assert client.get("/api/v1/products", headers=demo_hdrs).json()["total"] == 7

    # Re-seeding is idempotent
    seed_again = client.post("/api/v1/demo/seed")
    assert seed_again.status_code == 201
    assert seed_again.json()["already_seeded"] is True
