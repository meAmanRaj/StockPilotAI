from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.db.session import get_db
from app.schemas.common import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Service and database health check")
def health_check(db: Annotated[Session, Depends(get_db)]) -> HealthResponse:
    """Verify the API service is running and can execute a query against the database."""
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise AppException(
            code="DATABASE_UNAVAILABLE",
            message="Database health check failed.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        ) from exc

    return HealthResponse(
        status="healthy",
        database="connected",
        app=settings.APP_NAME,
        version=settings.APP_VERSION,
    )
