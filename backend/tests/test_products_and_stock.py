from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_workspace


def test_product_crud_and_pagination(client: TestClient) -> None:
    auth = register_workspace(client, "Prod WS", "Admin", "prod@ws.example")
    hdrs = auth_headers(auth["access_token"])

    for idx in range(1, 4):
        res = client.post(
            "/api/v1/products",
            headers=hdrs,
            json={
                "sku": f"SKU-00{idx}",
                "name": f"Product {idx}",
                "category": "Electronics" if idx <= 2 else "Packaging",
                "quantity": idx * 5,
                "unit_price": "19.99",
                "reorder_threshold": 6,
                "target_stock_level": 30,
            },
        )
        assert res.status_code == 201

    # Duplicate SKU in same workspace fails
    dup_res = client.post(
        "/api/v1/products",
        headers=hdrs,
        json={
            "sku": "SKU-001",
            "name": "Duplicate",
            "category": "Electronics",
            "quantity": 1,
            "unit_price": "10.00",
            "reorder_threshold": 2,
            "target_stock_level": 10,
        },
    )
    assert dup_res.status_code == 409

    page1 = client.get("/api/v1/products?page=1&page_size=2", headers=hdrs).json()
    assert page1["total"] == 3
    assert len(page1["items"]) == 2
    assert page1["total_pages"] == 2

    filtered = client.get("/api/v1/products?category=Packaging", headers=hdrs).json()
    assert filtered["total"] == 1
    assert filtered["items"][0]["sku"] == "SKU-003"

    # Low-stock endpoint (SKU-001 has qty 5 <= threshold 6)
    low_stock = client.get("/api/v1/products/low-stock", headers=hdrs).json()
    assert low_stock["total"] == 1
    assert low_stock["items"][0]["sku"] == "SKU-001"


def test_atomic_stock_adjustment_and_negative_guard(client: TestClient) -> None:
    auth = register_workspace(client, "Stock WS", "Admin", "stock@ws.example")
    hdrs = auth_headers(auth["access_token"])

    prod = client.post(
        "/api/v1/products",
        headers=hdrs,
        json={
            "sku": "STK-100",
            "name": "USB Cable",
            "category": "Accessories",
            "quantity": 10,
            "unit_price": "9.50",
            "reorder_threshold": 5,
            "target_stock_level": 25,
        },
    ).json()

    # Deduct 6 -> leaves 4 (triggers is_low_stock=True)
    res_deduct = client.post(
        f"/api/v1/products/{prod['id']}/adjust-stock",
        headers=hdrs,
        json={"delta": -6, "reason": "Customer fulfillment"},
    )
    assert res_deduct.status_code == 200
    assert res_deduct.json()["quantity"] == 4
    assert res_deduct.json()["is_low_stock"] is True

    # Attempt to deduct 5 when only 4 remain -> fails with INSUFFICIENT_STOCK
    res_fail = client.post(
        f"/api/v1/products/{prod['id']}/adjust-stock",
        headers=hdrs,
        json={"delta": -5, "reason": "Over-allocation"},
    )
    assert res_fail.status_code == 400
    assert res_fail.json()["error"]["code"] == "INSUFFICIENT_STOCK"

    # Verify quantity remained unchanged at 4
    current = client.get(f"/api/v1/products/{prod['id']}", headers=hdrs).json()
    assert current["quantity"] == 4
