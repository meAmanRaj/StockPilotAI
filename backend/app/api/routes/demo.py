from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.demo import DemoSeedResponse
from app.services import demo_service

router = APIRouter(prefix="/demo", tags=["Demo Workspace"])


@router.post(
    "/seed",
    response_model=DemoSeedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Load synthetic sample data into an isolated demo workspace",
)
def seed_demo(db: Annotated[Session, Depends(get_db)]) -> DemoSeedResponse:
    return demo_service.seed_demo_workspace(db)
