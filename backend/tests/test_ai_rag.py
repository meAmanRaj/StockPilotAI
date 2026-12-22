from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.services import rag_service
from tests.conftest import auth_headers, register_workspace


def _mock_genai_client(monkeypatch) -> None:
    """Mock Gemini client for deterministic offline Pytest execution."""
    fake_client = MagicMock()

    def fake_embed_content(model, contents, config=None):
        texts = [contents] if isinstance(contents, str) else list(contents)
        embeddings = []
        for idx, txt in enumerate(texts):
            vec = [0.0] * 768
            vec[0] = 1.0 if "webcam" in txt.lower() else 0.1
            vec[1] = 1.0 if "keyboard" in txt.lower() else 0.1
            vec[2] = float((idx + 1) % 5) / 10.0
            embeddings.append(SimpleNamespace(values=vec))
        return SimpleNamespace(embeddings=embeddings)

    def fake_generate_content(model, contents, config=None):
        return SimpleNamespace(
            text="### Low Stock\n- **ELEC-WEBCAM**: 0 units (advisory only)."
        )

    fake_client.models.embed_content.side_effect = fake_embed_content
    fake_client.models.generate_content.side_effect = fake_generate_content
    monkeypatch.setattr(rag_service, "_get_genai_client", lambda: fake_client)


def test_rag_sync_ask_and_workspace_isolation(client: TestClient, monkeypatch) -> None:
    rag_service.reset_ai_rate_limits()
    _mock_genai_client(monkeypatch)

    ws_a = register_workspace(client, "AI WS A", "Admin A", "aia@ws.example")
    ws_b = register_workspace(client, "AI WS B", "Admin B", "aib@ws.example")
    hdrs_a = auth_headers(ws_a["access_token"])
    hdrs_b = auth_headers(ws_b["access_token"])

    client.post(
        "/api/v1/products",
        headers=hdrs_a,
        json={
            "sku": "ELEC-WEBCAM",
            "name": "4K Studio Webcam",
            "category": "Electronics",
            "quantity": 0,
            "unit_price": "120.00",
            "reorder_threshold": 5,
            "target_stock_level": 24,
        },
    )

    sync_res = client.post("/api/v1/ai/sync", headers=hdrs_a)
    assert sync_res.status_code == 200
    assert sync_res.json()["newly_embedded"] >= 1

    # Re-syncing unchanged data embeds 0 new docs
    sync_again = client.post("/api/v1/ai/sync", headers=hdrs_a)
    assert sync_again.status_code == 200
    assert sync_again.json()["newly_embedded"] == 0

    status_a = client.get("/api/v1/ai/status", headers=hdrs_a).json()
    status_b = client.get("/api/v1/ai/status", headers=hdrs_b).json()
    assert status_a["indexed_documents"] >= 1
    assert status_b["indexed_documents"] == 0

    ask_res = client.post(
        "/api/v1/ai/ask",
        headers=hdrs_a,
        json={"question": "Which webcam is out of stock?", "top_k": 3, "auto_sync": True},
    )
    assert ask_res.status_code == 200
    data = ask_res.json()
    assert "ELEC-WEBCAM" in data["answer"]
    assert all(src["title"] != "Activity — ai.copilot_queried" for src in data["sources"])


def test_ai_rate_limit_enforced(client: TestClient, monkeypatch) -> None:
    rag_service.reset_ai_rate_limits()
    _mock_genai_client(monkeypatch)
    settings = get_settings()
    original_limit = settings.AI_RATE_LIMIT_PER_MINUTE
    settings.AI_RATE_LIMIT_PER_MINUTE = 2

    try:
        ws = register_workspace(client, "Rate WS", "Admin", "rate@ws.example")
        hdrs = auth_headers(ws["access_token"])

        for _ in range(2):
            res = client.post(
                "/api/v1/ai/ask",
                headers=hdrs,
                json={"question": "Inventory summary?", "auto_sync": False},
            )
            assert res.status_code == 200

        blocked = client.post(
            "/api/v1/ai/ask",
            headers=hdrs,
            json={"question": "Third call", "auto_sync": False},
        )
        assert blocked.status_code == 429
        assert blocked.json()["error"]["code"] == "AI_RATE_LIMIT_EXCEEDED"
    finally:
        settings.AI_RATE_LIMIT_PER_MINUTE = original_limit
        rag_service.reset_ai_rate_limits()
