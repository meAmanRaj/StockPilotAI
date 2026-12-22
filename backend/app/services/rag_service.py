import hashlib
import math
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, List, Optional, Tuple

from fastapi import status
from google import genai
from google.genai import types
from pgvector.sqlalchemy import Vector
from sqlalchemy import cast
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models.activity_log import ActivityLog
from app.models.knowledge_document import KnowledgeDocument
from app.models.product import Product
from app.models.purchase_order import PurchaseOrder
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.ai import AiStatusResponse, CopilotAskResponse, RagSourceItem, RagSyncResponse
from app.services.activity_helper import record_activity
from app.services.analytics_service import get_dashboard_stats, get_replenishment_recommendations

_RATE_LOCK = threading.Lock()
_WORKSPACE_REQUEST_TIMESTAMPS: Dict[int, Deque[float]] = defaultdict(deque)


def check_ai_rate_limit(workspace_id: int) -> None:
    """Enforce a per-workspace sliding-window rate limit on AI Copilot calls."""
    limit = get_settings().AI_RATE_LIMIT_PER_MINUTE
    if limit <= 0:
        return
    now = time.monotonic()
    window_start = now - 60.0
    with _RATE_LOCK:
        timestamps = _WORKSPACE_REQUEST_TIMESTAMPS[workspace_id]
        while timestamps and timestamps[0] < window_start:
            timestamps.popleft()
        if len(timestamps) >= limit:
            raise AppException(
                code="AI_RATE_LIMIT_EXCEEDED",
                message=f"AI Copilot rate limit exceeded ({limit} requests/minute per workspace).",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        timestamps.append(now)


def reset_ai_rate_limits() -> None:
    """Clear in-memory AI rate limit buckets (used in tests)."""
    with _RATE_LOCK:
        _WORKSPACE_REQUEST_TIMESTAMPS.clear()


def _get_genai_client() -> genai.Client:
    settings = get_settings()
    if not settings.GEMINI_API_KEY:
        raise AppException(
            code="AI_NOT_CONFIGURED",
            message="Gemini API key is not configured on the server.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return genai.Client(api_key=settings.GEMINI_API_KEY)


def _embed_texts(client: genai.Client, texts: List[str]) -> List[List[float]]:
    """Generate 768-dimensional embeddings using Gemini embedding model."""
    if not texts:
        return []
    settings = get_settings()
    response = client.models.embed_content(
        model=settings.GEMINI_EMBEDDING_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(output_dimensionality=settings.EMBEDDING_DIMENSIONS),
    )
    return [list(item.values) for item in response.embeddings]


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _hash_content(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _build_workspace_documents(db: Session, workspace_id: int) -> List[Tuple[str, int, str, str]]:
    """Build canonical text chunks from workspace PostgreSQL tables, excluding AI query logs."""
    docs: List[Tuple[str, int, str, str]] = []

    products = (
        db.query(Product)
        .options(joinedload(Product.default_supplier))
        .filter(Product.workspace_id == workspace_id)
        .all()
    )
    for p in products:
        supplier_name = p.default_supplier.name if p.default_supplier else "None assigned"
        stock_state = (
            "OUT OF STOCK"
            if p.quantity == 0
            else "LOW STOCK"
            if p.quantity <= p.reorder_threshold
            else "HEALTHY STOCK"
        )
        content = (
            f"Product SKU {p.sku}: {p.name}. Category: {p.category}. "
            f"Status: {stock_state}. Quantity on hand: {p.quantity}. "
            f"Reorder threshold: {p.reorder_threshold}. Target stock level: {p.target_stock_level}. "
            f"Unit price: ${p.unit_price}. Default supplier: {supplier_name}. "
            f"Description: {p.description or 'N/A'}."
        )
        docs.append(("product", p.id, f"Product {p.sku} — {p.name}", content))

    suppliers = db.query(Supplier).filter(Supplier.workspace_id == workspace_id).all()
    for s in suppliers:
        content = (
            f"Supplier '{s.name}'. Contact: {s.contact_name or 'N/A'}, "
            f"Email: {s.email or 'N/A'}, Phone: {s.phone or 'N/A'}, "
            f"Lead time: {s.lead_time_days} days, Active: {s.is_active}. "
            f"Address: {s.address or 'N/A'}."
        )
        docs.append(("supplier", s.id, f"Supplier — {s.name}", content))

    orders = (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.supplier), joinedload(PurchaseOrder.items))
        .filter(PurchaseOrder.workspace_id == workspace_id)
        .all()
    )
    for o in orders:
        sup_name = o.supplier.name if o.supplier else f"Supplier #{o.supplier_id}"
        content = (
            f"Purchase Order {o.order_number} with supplier '{sup_name}'. "
            f"Status: {o.status.value}. Total amount: ${o.total_amount}. "
            f"Line items count: {len(o.items)}. Notes: {o.notes or 'None'}."
        )
        docs.append(("purchase_order", o.id, f"Purchase Order {o.order_number}", content))

    # Exclude AI copilot query logs (ai.*) so previous questions do not pollute RAG retrieval
    recent_logs = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.workspace_id == workspace_id,
            ActivityLog.action.not_like("ai.%"),
        )
        .order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc())
        .limit(10)
        .all()
    )
    for log in recent_logs:
        content = (
            f"Activity {log.action} on {log.entity_type} "
            f"at {log.created_at.isoformat()}: {log.summary}"
        )
        docs.append(("activity_log", log.id, f"Activity — {log.action}", content))

    return docs


def sync_workspace_knowledge(db: Session, workspace_id: int) -> RagSyncResponse:
    """Sync workspace PostgreSQL data into pgvector embeddings (only embeds changed docs)."""
    settings = get_settings()
    client = _get_genai_client()
    raw_docs = _build_workspace_documents(db, workspace_id)

    existing_rows = (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.workspace_id == workspace_id)
        .all()
    )
    existing_map = {(r.source_type, r.source_id): r for r in existing_rows}

    active_keys = {(st, sid) for st, sid, _, _ in raw_docs}
    for key, row in list(existing_map.items()):
        if key not in active_keys:
            db.delete(row)

    to_embed: List[Tuple[str, int, str, str, str, Optional[KnowledgeDocument]]] = []
    unchanged = 0

    for source_type, source_id, title, content in raw_docs:
        c_hash = _hash_content(content)
        existing = existing_map.get((source_type, source_id))
        if existing and existing.content_hash == c_hash and existing.embedding is not None:
            unchanged += 1
        else:
            to_embed.append((source_type, source_id, title, content, c_hash, existing))

    newly_embedded = 0
    if to_embed:
        batch_size = 20
        for start in range(0, len(to_embed), batch_size):
            batch = to_embed[start : start + batch_size]
            vectors = _embed_texts(client, [item[3] for item in batch])
            for (source_type, source_id, title, content, c_hash, existing), vec in zip(batch, vectors):
                if existing is not None:
                    existing.title = title
                    existing.content = content
                    existing.content_hash = c_hash
                    existing.embedding = vec
                else:
                    db.add(
                        KnowledgeDocument(
                            workspace_id=workspace_id,
                            source_type=source_type,
                            source_id=source_id,
                            title=title,
                            content=content,
                            content_hash=c_hash,
                            embedding=vec,
                        )
                    )
                newly_embedded += 1

    db.commit()
    return RagSyncResponse(
        workspace_id=workspace_id,
        total_documents=len(raw_docs),
        newly_embedded=newly_embedded,
        unchanged=unchanged,
        embedding_model=settings.GEMINI_EMBEDDING_MODEL,
    )


def retrieve_relevant_documents(
    db: Session,
    workspace_id: int,
    query: str,
    top_k: int = 6,
) -> List[Tuple[KnowledgeDocument, float]]:
    """Retrieve top-k relevant workspace documents using pgvector cosine distance."""
    client = _get_genai_client()
    query_vec = _embed_texts(client, [query])[0]

    dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"
    if dialect_name == "postgresql":
        distance_expr = cast(KnowledgeDocument.embedding, Vector(768)).cosine_distance(query_vec)
        rows = (
            db.query(KnowledgeDocument, (1.0 - distance_expr).label("similarity"))
            .filter(
                KnowledgeDocument.workspace_id == workspace_id,
                KnowledgeDocument.embedding.is_not(None),
                KnowledgeDocument.title.not_like("Activity — ai.%"),
            )
            .order_by(distance_expr.asc())
            .limit(top_k)
            .all()
        )
        results = [(doc, round(float(sim), 4)) for doc, sim in rows]
        filtered = [(doc, sim) for doc, sim in results if sim >= 0.25]
        return filtered if filtered else results[:1]

    # SQLite fallback for isolated unit tests
    candidates = (
        db.query(KnowledgeDocument)
        .filter(
            KnowledgeDocument.workspace_id == workspace_id,
            KnowledgeDocument.embedding.is_not(None),
            KnowledgeDocument.title.not_like("Activity — ai.%"),
        )
        .all()
    )
    scored = [
        (doc, round(_cosine_similarity(query_vec, list(doc.embedding or [])), 4))
        for doc in candidates
    ]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:top_k]


def ask_copilot(
    db: Session,
    user: User,
    question: str,
    top_k: int = 6,
    auto_sync: bool = True,
) -> CopilotAskResponse:
    """Run full RAG pipeline: rate limit -> sync pgvector -> vector search -> fresh SQL -> Gemini."""
    check_ai_rate_limit(user.workspace_id)
    settings = get_settings()
    client = _get_genai_client()

    synced_count = 0
    if auto_sync:
        sync_res = sync_workspace_knowledge(db, user.workspace_id)
        synced_count = sync_res.newly_embedded

    retrieved = retrieve_relevant_documents(db, user.workspace_id, question, top_k=top_k)

    # Fresh authorized SQL records for exact quantities, low-stock counts, and replenishment math
    dashboard = get_dashboard_stats(db, user.workspace_id)
    recommendations = get_replenishment_recommendations(db, user.workspace_id)
    fresh_products = (
        db.query(Product)
        .options(joinedload(Product.default_supplier))
        .filter(Product.workspace_id == user.workspace_id)
        .order_by(Product.quantity.asc(), Product.sku.asc())
        .limit(50)
        .all()
    )

    fresh_inventory_table = "\n".join(
        f"- {p.sku} | {p.name} | category={p.category} | qty={p.quantity} | "
        f"reorder_threshold={p.reorder_threshold} | target={p.target_stock_level} | "
        f"unit_price=${p.unit_price} | low_stock={p.is_low_stock} | "
        f"supplier={p.default_supplier.name if p.default_supplier else 'Unassigned'}"
        for p in fresh_products
    )
    retrieved_context = "\n".join(
        f"- [{doc.source_type}] {doc.title} (similarity={score:.2f}): {doc.content}"
        for doc, score in retrieved
    )
    rec_context = "\n".join(
        f"- {r.sku} ({r.product_name}): qty={r.current_quantity}, threshold={r.reorder_threshold}, "
        f"recommended_order={r.recommended_order_quantity}, est_cost=${r.estimated_cost}, "
        f"urgency={r.urgency}, supplier={r.suggested_supplier_name or 'Unassigned'}"
        for r in recommendations.recommendations
    )

    prompt = (
        f"FRESH AUTHORIZED POSTGRESQL KPIs:\n"
        f"- Total SKUs: {dashboard.total_products}, Total Units: {dashboard.total_inventory_units}, "
        f"Total Value: ${dashboard.total_inventory_value}\n"
        f"- Low-Stock Count: {dashboard.low_stock_count}, Out-of-Stock Count: {dashboard.out_of_stock_count}\n"
        f"- Pending Orders: {dashboard.pending_orders_count}, Approved Orders: {dashboard.approved_orders_count}, "
        f"Received Orders: {dashboard.received_orders_count}\n\n"
        f"FRESH AUTHORIZED SQL INVENTORY RECORDS:\n"
        f"{fresh_inventory_table or 'No products in workspace.'}\n\n"
        f"FRESH REPLENISHMENT RECOMMENDATIONS (ADVISORY ONLY, NEVER AUTO-ORDERED):\n"
        f"{rec_context or 'All SKUs are above reorder thresholds.'}\n\n"
        f"RETRIEVED PGVECTOR SEMANTIC CONTEXT:\n"
        f"{retrieved_context or 'No indexed documents found.'}\n\n"
        f"USER QUESTION:\n{question}"
    )

    response = client.models.generate_content(
        model=settings.GEMINI_CHAT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are StockPilot AI Copilot, an intelligent inventory and order management assistant. "
                "Use ONLY the provided fresh authorized SQL records, KPIs, replenishment recommendations, "
                "and retrieved pgvector context. Format your response in clean Markdown using headings (###), "
                "bold key metrics, bullet lists, and Markdown tables when comparing multiple SKUs or orders. "
                "Never invent products, quantities, or orders. Always note when giving replenishment advice "
                "that recommendations are advisory only and never place real orders automatically."
            ),
            temperature=0.2,
        ),
    )

    answer_text = (response.text or "").strip() or "I could not generate a response from the workspace context."

    record_activity(
        db=db,
        workspace_id=user.workspace_id,
        user_id=user.id,
        action="ai.copilot_queried",
        entity_type="knowledge_document",
        entity_id=None,
        summary=f"Queried AI Copilot: '{question[:80]}'",
        details={"sources_used": len(retrieved)},
    )
    db.commit()

    return CopilotAskResponse(
        answer=answer_text,
        model=settings.GEMINI_CHAT_MODEL,
        embedding_model=settings.GEMINI_EMBEDDING_MODEL,
        synced_documents=synced_count,
        sources=[
            RagSourceItem(
                source_type=doc.source_type,
                source_id=doc.source_id,
                title=doc.title,
                similarity_score=score,
            )
            for doc, score in retrieved
        ],
    )


def get_ai_status(db: Session, workspace_id: int) -> AiStatusResponse:
    """Return Gemini configuration and pgvector index count for the workspace."""
    settings = get_settings()
    count = (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.workspace_id == workspace_id)
        .count()
    )
    return AiStatusResponse(
        gemini_configured=bool(settings.GEMINI_API_KEY),
        chat_model=settings.GEMINI_CHAT_MODEL,
        embedding_model=settings.GEMINI_EMBEDDING_MODEL,
        indexed_documents=count,
    )
