"""GET /api/search - free-text and structured search across the dataset."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query

from app.models.enums import InstituteType
from app.models.schemas import SearchResponse
from app.services.data_loader import get_dataset
from app.services.lookup_service import search_cutoffs
from app.utils.exceptions import DatasetError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("", response_model=SearchResponse)
def search(
    q: str | None = Query(default=None, description="Free-text search across institute and branch name"),
    institute_type: InstituteType | None = Query(default=None),
    state: str | None = Query(default=None),
    branch: str | None = Query(default=None, description="Substring match on branch name"),
    limit: int = Query(default=100, ge=1, le=500),
) -> SearchResponse:
    """Search institutes/branches by free text, institute type, state, or branch."""
    try:
        dataset = get_dataset()
    except DatasetError as exc:
        logger.error("Dataset error while searching: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    results, total = search_cutoffs(
        dataset.df, query=q, institute_type=institute_type, state=state, branch=branch, limit=limit,
    )
    return SearchResponse(results=results, total_matches=total)
