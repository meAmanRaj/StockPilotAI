from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.api.routes.health import router as health_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers


def _resolve_static_dir() -> Path | None:
    """Locate built React static assets when running as a unified web service."""
    settings = get_settings()
    candidates = []
    if settings.STATIC_DIR:
        candidates.append(Path(settings.STATIC_DIR))
    backend_root = Path(__file__).resolve().parents[2]
    candidates.extend([backend_root / "static", backend_root.parent / "frontend" / "dist"])
    for path in candidates:
        if path.is_dir() and (path / "index.html").is_file():
            return path
    return None


def create_app() -> FastAPI:
    """Application factory for StockPilot AI."""
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "StockPilot AI — Intelligent Inventory & Order Management System API. "
            "Multi-tenant workspace isolation, role-based access control, atomic stock "
            "transactions, purchase order workflows, and Gemini + pgvector RAG Copilot."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(health_router)
    app.include_router(api_router)

    static_dir = _resolve_static_dir()
    if static_dir is not None:
        assets_dir = static_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str):
            if full_path.startswith("api/") or full_path in {"api", "health", "docs", "redoc", "openapi.json"}:
                raise HTTPException(status_code=404, detail="Endpoint not found.")
            candidate = (static_dir / full_path).resolve()
            if full_path and candidate.is_file() and candidate.is_relative_to(static_dir.resolve()):
                return FileResponse(candidate)
            return FileResponse(static_dir / "index.html")

    return app


app = create_app()
