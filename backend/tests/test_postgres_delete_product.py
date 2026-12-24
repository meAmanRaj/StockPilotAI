from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_workspace
from tests.test_postgres_receive_stock import pg_client  # noqa: F401 - pytest fixture


def test_pg_delete_unreferenced_product_succeeds(pg_client: TestClient) -> None:
    auth = register_workspace(pg_client, "PG Del OK WS", "Admin", "pgdelok@ws.example")
    hdrs = auth_headers(auth["access_token"])

    prod = pg_client.post(
        "/api/v1/products",
        headers=hdrs,
        json={
            "sku": "PG-DEL-FREE",
            "name": "Standalone Product",
            "category": "Hardware",
            "quantity": 10,
            "unit_price": "19.99",
            "reorder_threshold": 2,
            "target_stock_level": 20,
        },
    ).json()

    del_res = pg_client.delete(f"/api/v1/products/{prod['id']}", headers=hdrs)
    assert del_res.status_code == 200
    assert pg_client.get(f"/api/v1/products/{prod['id']}", headers=hdrs).status_code == 404


def test_pg_delete_product_referenced_by_order_returns_409(pg_client: TestClient) -> None:
    auth = register_workspace(pg_client, "PG Del Block WS", "Admin", "pgdelblk@ws.example")
    hdrs = auth_headers(auth["access_token"])

    sup = pg_client.post("/api/v1/suppliers", headers=hdrs, json={"name": "Protected Sup"}).json()
    prod = pg_client.post(
        "/api/v1/products",
        headers=hdrs,
        json={
            "sku": "PG-DEL-USED",
            "name": "Ordered Product",
            "category": "Hardware",
            "quantity": 5,
            "unit_price": "45.00",
            "reorder_threshold": 3,
            "target_stock_level": 15,
        },
    ).json()
    po = pg_client.post(
        "/api/v1/orders",
        headers=hdrs,
        json={
            "supplier_id": sup["id"],
            "items": [{"product_id": prod["id"], "quantity_ordered": 8}],
        },
    ).json()

    del_res = pg_client.delete(f"/api/v1/products/{prod['id']}", headers=hdrs)
    assert del_res.status_code == 409
    err = del_res.json()["error"]
    assert err["code"] == "CONFLICT"
    assert "PG-DEL-USED" in err["message"]
    assert "purchase orders" in err["message"].lower()

    # Product and purchase order remain intact
    assert pg_client.get(f"/api/v1/products/{prod['id']}", headers=hdrs).status_code == 200
    assert pg_client.get(f"/api/v1/orders/{po['id']}", headers=hdrs).status_code == 200
