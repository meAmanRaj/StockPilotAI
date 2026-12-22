from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_workspace


def test_supplier_crud(client: TestClient) -> None:
    auth = register_workspace(client, "Sup WS", "Admin", "sup@ws.example")
    hdrs = auth_headers(auth["access_token"])

    create_res = client.post(
        "/api/v1/suppliers",
        headers=hdrs,
        json={
            "name": "Global Components Ltd",
            "contact_name": "Priya Nair",
            "email": "priya@globalcomp.example",
            "lead_time_days": 5,
        },
    )
    assert create_res.status_code == 201
    sup_id = create_res.json()["id"]

    list_res = client.get("/api/v1/suppliers", headers=hdrs)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    patch_res = client.patch(
        f"/api/v1/suppliers/{sup_id}",
        headers=hdrs,
        json={"lead_time_days": 3, "is_active": False},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["lead_time_days"] == 3
    assert patch_res.json()["is_active"] is False

    del_res = client.delete(f"/api/v1/suppliers/{sup_id}", headers=hdrs)
    assert del_res.status_code == 200
    assert client.get(f"/api/v1/suppliers/{sup_id}", headers=hdrs).status_code == 404
