from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import (
    ActivityLogResponse,
    DashboardStatsResponse,
    RecommendationsResponse,
)
from app.schemas.common import PaginatedResponse
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Analytics & Replenishment"])


@router.get(
    "/dashboard",
    response_model=DashboardStatsResponse,
    summary="Get workspace inventory and order dashboard KPIs",
)
def get_dashboard(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DashboardStatsResponse:
    return analytics_service.get_dashboard_stats(db, current_user.workspace_id)


@router.get(
    "/recommendations",
    response_model=RecommendationsResponse,
    summary="Get automated replenishment recommendations (advisory only, never places real orders)",
)
def get_recommendations(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RecommendationsResponse:
    return analytics_service.get_replenishment_recommendations(db, current_user.workspace_id)


@router.get(
    "/activity-logs",
    response_model=PaginatedResponse[ActivityLogResponse],
    summary="List workspace activity logs",
)
def list_activity_logs(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginatedResponse[ActivityLogResponse]:
    items, total = analytics_service.list_activity_logs(
        db=db,
        workspace_id=current_user.workspace_id,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)
