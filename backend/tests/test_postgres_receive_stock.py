import os
import uuid
from collections.abc import Generator

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.db.session import get_db
from app.main import app as fastapi_app
from app.services import order_service
from tests.conftest import auth_headers, register_workspace


def _resolve_postgres_url() -> str | None:
    """Resolve PostgreSQL URL from TEST_POSTGRES_URL or backend/.env without exposing credentials."""
    env_url = os.environ.get("TEST_POSTGRES_URL")
    if not env_url:
        env_values = dotenv_values(".env")
        env_url = env_values.get("DATABASE_URL")
    if not env_url:
        return None
    if env_url.startswith("postgres://"):
        env_url = env_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif env_url.startswith("postgresql://"):
        env_url = env_url.replace("postgresql://", "postgresql+psycopg://", 1)
    if not env_url.startswith("postgresql"):
        return None
    return env_url


@pytest.fixture()
def pg_client() -> Generator[TestClient, None, None]:
    """Provision an isolated temporary PostgreSQL schema per test and tear it down afterwards."""
    pg_url = _resolve_postgres_url()
    if not pg_url:
        pytest.skip("PostgreSQL URL not configured for isolated PG regression tests.")

    schema_name = f"test_ws_{uuid.uuid4().hex[:12]}"
    admin_engine = create_engine(pg_url, isolation_level="AUTOCOMMIT", pool_pre_ping=True)

    try:
        with admin_engine.connect() as conn:
            conn.execute(text(f'CREATE SCHEMA "{schema_name}"'))
    except Exception as exc:
        admin_engine.dispose()
        pytest.skip(f"PostgreSQL server unreachable in current environment: {type(exc).__name__}")

    test_engine = create_engine(pg_url, pool_pre_ping=True)

    @event.listens_for(test_engine, "connect")
    def _set_search_path(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute(f'SET search_path TO "{schema_name}", public')
        cursor.close()
    TestingSessionLocal = sessionmaker(bind=test_engine, autocommit=False, autoflush=False, class_=Session)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(fastapi_app, raise_server_exceptions=False) as client:
            yield client
    finally:
        fastapi_app.dependency_overrides.clear()
        test_engine.dispose()
        with admin_engine.connect() as conn:
            conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE'))
        admin_engine.dispose()


def test_pg_receive_approved_order_and_prevent_duplicate(pg_client: TestClient) -> None:
    admin_auth = register_workspace(pg_client, "PG Order WS", "Admin", "pgadmin@ws.example")
    admin_hdrs = auth_headers(admin_auth["access_token"])

    pg_client.post(
        "/api/v1/auth/users",
        headers=admin_hdrs,
        json={
            "full_name": "PG Staff",
            "email": "pgstaff@ws.example",
            "password": "StaffPassword123!",
            "role": "employee",
        },
    )
    emp_login = pg_client.post(
        "/api/v1/auth/login",
        json={"email": "pgstaff@ws.example", "password": "StaffPassword123!"},
    )
    emp_hdrs = auth_headers(emp_login.json()["access_token"])

    sup = pg_client.post("/api/v1/suppliers", headers=admin_hdrs, json={"name": "PG Supply"}).json()
    p1 = pg_client.post(
        "/api/v1/products",
        headers=admin_hdrs,
        json={
            "sku": "PG-SKU-1",
            "name": "PG Sensor",
            "category": "Hardware",
            "quantity": 3,
            "unit_price": "25.00",
            "reorder_threshold": 5,
            "target_stock_level": 20,
        },
    ).json()
    p2 = pg_client.post(
        "/api/v1/products",
        headers=admin_hdrs,
        json={
            "sku": "PG-SKU-2",
            "name": "PG Gateway",
            "category": "Hardware",
            "quantity": 1,
            "unit_price": "80.00",
            "reorder_threshold": 4,
            "target_stock_level": 15,
        },
    ).json()

    po = pg_client.post(
        "/api/v1/orders",
        headers=emp_hdrs,
        json={
            "supplier_id": sup["id"],
            "items": [
                {"product_id": p1["id"], "quantity_ordered": 10},
                {"product_id": p2["id"], "quantity_ordered": 5},
            ],
        },
    ).json()

    # Admin approves
    app_res = pg_client.post(f"/api/v1/orders/{po['id']}/approve", headers=admin_hdrs)
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "approved"

    # Employee receives on real PostgreSQL (exercises FOR UPDATE OF purchase_orders + selectinload)
    rec_res = pg_client.post(f"/api/v1/orders/{po['id']}/receive", headers=emp_hdrs)
    assert rec_res.status_code == 200, rec_res.text
    rec_data = rec_res.json()
    assert rec_data["status"] == "received"
    assert sorted(i["quantity_received"] for i in rec_data["items"]) == [5, 10]

    assert pg_client.get(f"/api/v1/products/{p1['id']}", headers=admin_hdrs).json()["quantity"] == 13
    assert pg_client.get(f"/api/v1/products/{p2['id']}", headers=admin_hdrs).json()["quantity"] == 6

    # Duplicate receive is blocked
    dup_res = pg_client.post(f"/api/v1/orders/{po['id']}/receive", headers=emp_hdrs)
    assert dup_res.status_code == 409
    assert pg_client.get(f"/api/v1/products/{p1['id']}", headers=admin_hdrs).json()["quantity"] == 13


def test_pg_receive_order_rolls_back_on_error(pg_client: TestClient, monkeypatch) -> None:
    admin_auth = register_workspace(pg_client, "PG Rollback WS", "Admin", "pgrollback@ws.example")
    hdrs = auth_headers(admin_auth["access_token"])

    sup = pg_client.post("/api/v1/suppliers", headers=hdrs, json={"name": "Rollback Sup"}).json()
    prod = pg_client.post(
        "/api/v1/products",
        headers=hdrs,
        json={
            "sku": "PG-RB-1",
            "name": "Rollback Item",
            "category": "Hardware",
            "quantity": 7,
            "unit_price": "15.00",
            "reorder_threshold": 5,
            "target_stock_level": 20,
        },
    ).json()
    po = pg_client.post(
        "/api/v1/orders",
        headers=hdrs,
        json={"supplier_id": sup["id"], "items": [{"product_id": prod["id"], "quantity_ordered": 12}]},
    ).json()
    assert pg_client.post(f"/api/v1/orders/{po['id']}/approve", headers=hdrs).status_code == 200

    def fail_activity(*args, **kwargs):
        raise RuntimeError("Simulated mid-transaction failure")

    monkeypatch.setattr(order_service, "record_activity", fail_activity)

    rec_res = pg_client.post(f"/api/v1/orders/{po['id']}/receive", headers=hdrs)
    assert rec_res.status_code == 500

    # Verify both product quantity and order status were rolled back cleanly
    assert pg_client.get(f"/api/v1/products/{prod['id']}", headers=hdrs).json()["quantity"] == 7
    assert pg_client.get(f"/api/v1/orders/{po['id']}", headers=hdrs).json()["status"] == "approved"


def test_pg_receive_order_workspace_isolation_and_stock_adjust(pg_client: TestClient) -> None:
    ws_a = register_workspace(pg_client, "PG ISO A", "Admin A", "pgisoa@ws.example")
    ws_b = register_workspace(pg_client, "PG ISO B", "Admin B", "pgisob@ws.example")
    hdrs_a = auth_headers(ws_a["access_token"])
    hdrs_b = auth_headers(ws_b["access_token"])

    sup_a = pg_client.post("/api/v1/suppliers", headers=hdrs_a, json={"name": "Sup A"}).json()
    prod_a = pg_client.post(
        "/api/v1/products",
        headers=hdrs_a,
        json={
            "sku": "PG-ISO-1",
            "name": "Isolated Item",
            "category": "Hardware",
            "quantity": 10,
            "unit_price": "20.00",
            "reorder_threshold": 3,
            "target_stock_level": 20,
        },
    ).json()
    po_a = pg_client.post(
        "/api/v1/orders",
        headers=hdrs_a,
        json={"supplier_id": sup_a["id"], "items": [{"product_id": prod_a["id"], "quantity_ordered": 5}]},
    ).json()
    assert pg_client.post(f"/api/v1/orders/{po_a['id']}/approve", headers=hdrs_a).status_code == 200

    # Workspace B cannot receive Workspace A's order
    cross_res = pg_client.post(f"/api/v1/orders/{po_a['id']}/receive", headers=hdrs_b)
    assert cross_res.status_code == 404
    assert pg_client.get(f"/api/v1/orders/{po_a['id']}", headers=hdrs_a).json()["status"] == "approved"

    # Atomic stock adjustment with FOR UPDATE OF products works on PostgreSQL
    adj_res = pg_client.post(
        f"/api/v1/products/{prod_a['id']}/adjust-stock",
        headers=hdrs_a,
        json={"delta": -4, "reason": "PG cycle count"},
    )
    assert adj_res.status_code == 200
    assert adj_res.json()["quantity"] == 6
