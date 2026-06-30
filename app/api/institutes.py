"""GET /api/institutes - browse institutes in the dataset."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query

from app.models.enums import InstituteType
from app.models.schemas import InstituteInfo
from app.services.data_loader import get_dataset
from app.services.lookup_service import list_institutes
from app.utils.exceptions import DatasetError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/institutes", tags=["institutes"])


@router.get("", response_model=list[InstituteInfo])
def get_institutes(
    institute_type: InstituteType | None = Query(default=None, description="Filter by IIT/NIT/IIIT/GFTI"),
) -> list[InstituteInfo]:
    """List all institutes in the dataset, optionally filtered by type."""
    try:
        dataset = get_dataset()
    except DatasetError as exc:
        logger.error("Dataset error while listing institutes: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return list_institutes(dataset.df, institute_type)
