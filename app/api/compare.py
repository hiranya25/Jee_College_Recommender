"""POST /api/compare - side-by-side comparison of 2-4 prior recommendation results."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.models.schemas import CompareRequest, CompareResponse
from app.services.result_cache import get_results

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/compare", tags=["compare"])


@router.post("", response_model=CompareResponse)
def compare(request: CompareRequest) -> CompareResponse:
    """Look up 2-4 previously generated recommendation results by id, for
    side-by-side display. Result ids come from a prior /api/recommendations
    response; they're only valid for the lifetime of the server process.
    """
    items = get_results(request.result_ids)

    if not items:
        raise HTTPException(
            status_code=404,
            detail="None of the supplied result_ids were found. They may have expired - "
                   "please re-run a recommendation search and try comparing again.",
        )
    if len(items) < 2:
        raise HTTPException(
            status_code=404,
            detail=f"Only {len(items)} of the supplied result_ids were found, but comparison "
                   f"needs at least 2. Some ids may have expired.",
        )

    return CompareResponse(items=items)
