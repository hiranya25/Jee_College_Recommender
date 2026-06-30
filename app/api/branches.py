"""GET /api/branches - browse branches/programs in the dataset."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query

from app.models.enums import BranchCategory
from app.models.schemas import BranchInfo
from app.services.data_loader import get_dataset
from app.services.lookup_service import list_branches
from app.utils.exceptions import DatasetError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/branches", tags=["branches"])


@router.get("", response_model=list[BranchInfo])
def get_branches(
    category: BranchCategory | None = Query(default=None, description="Filter by branch category"),
) -> list[BranchInfo]:
    """List all distinct branches/programs in the dataset, optionally filtered
    by broad subject category.
    """
    try:
        dataset = get_dataset()
    except DatasetError as exc:
        logger.error("Dataset error while listing branches: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    category_value = category.value if category else None
    return list_branches(dataset.df, category_value)
