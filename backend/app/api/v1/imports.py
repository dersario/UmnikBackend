from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import PlainTextResponse

from app.api.deps import get_current_user
from app.db.models.user import User
from app.schemas.imports import (
    DatasetVersionRead,
    ImportEntityType,
    ImportJobRead,
    ImportMode,
    RollbackResponse,
)

router = APIRouter(prefix="/imports", tags=["imports"])


@router.post(
    "/upload",
    response_model=ImportJobRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Загрузка файла данных CSV / XLSX / GeoJSON (ЗД-1…ЗД-5)",
)
async def upload_import_file(
    file: UploadFile = File(..., description="Файл CSV, XLSX или GeoJSON"),
    entity_type: ImportEntityType = Form(..., description="Целевая сущность"),
    import_mode: ImportMode = Form(default="append", description="Режим загрузки"),
    error_threshold: int = Form(default=100, ge=0, le=100000),
    period_from: datetime | None = Form(default=None),
    period_to: datetime | None = Form(default=None),
    description: str | None = Form(default=None, max_length=1000),
    _current_user: User = Depends(get_current_user),
) -> ImportJobRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.3 / 2.3",
    )


@router.get(
    "/jobs/{job_id}",
    response_model=ImportJobRead,
    summary="Статус и прогресс задания импорта",
)
async def get_import_job(
    job_id: int,
    _current_user: User = Depends(get_current_user),
) -> ImportJobRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.3 / 2.3",
    )


@router.get(
    "/jobs/{job_id}/errors.csv",
    response_class=PlainTextResponse,
    summary="Скачать CSV-отчёт ошибок валидации импорта (ЗД-4)",
)
async def download_import_errors_csv(
    job_id: int,
    _current_user: User = Depends(get_current_user),
) -> PlainTextResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.3",
    )


@router.get(
    "/versions",
    response_model=list[DatasetVersionRead],
    summary="Список версий наборов данных (ЗД-6)",
)
async def list_dataset_versions(
    _current_user: User = Depends(get_current_user),
) -> list[DatasetVersionRead]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.3 / 2.3",
    )


@router.post(
    "/versions/{version_id}/rollback",
    response_model=RollbackResponse,
    summary="Откат версии набора данных с проверкой контрольных сумм (ЗД-6)",
)
async def rollback_dataset_version(
    version_id: int,
    _current_user: User = Depends(get_current_user),
) -> RollbackResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.3",
    )


@router.get(
    "/templates/{entity_type}",
    response_class=PlainTextResponse,
    summary="Скачать эталонный CSV-шаблон для сущности (ЗД-7)",
)
async def download_import_template(
    entity_type: ImportEntityType,
    _current_user: User = Depends(get_current_user),
) -> PlainTextResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.3",
    )
