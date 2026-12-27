from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.db.models.user import User
from app.schemas.dashboard import DashboardSummaryRead

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get(
    "/summary",
    response_model=DashboardSummaryRead,
    summary="Сводная панель показателей (ИН-7)",
)
async def get_dashboard_summary(
    _current_user: User = Depends(get_current_user),
) -> DashboardSummaryRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.2",
    )
