"""POST /api/recommendations - the core recommendation endpoint."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.models.schemas import RecommendationRequest, RecommendationResponse
from app.recommendation.engine import generate_recommendations
from app.services.data_loader import get_dataset
from app.services.result_cache import store_results
from app.utils.exceptions import DatasetError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.post("", response_model=RecommendationResponse)
def get_recommendations(request: RecommendationRequest) -> RecommendationResponse:
    """Generate a ranked list of institute+branch recommendations for a
    student profile.

    - Provide `jee_advanced_rank` only -> IIT recommendations.
    - Provide `jee_main_rank` only -> NIT/IIIT/GFTI recommendations.
    - Provide both -> a single unified list spanning all four institute types.
    """
    try:
        dataset = get_dataset()
    except DatasetError as exc:
        logger.error("Dataset error while serving recommendations: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    results, insights = generate_recommendations(
        df=dataset.df,
        profile=request.profile,
        institute_types=request.institute_types,
        limit=request.limit,
    )

    store_results(results)

    return RecommendationResponse(results=results, insights=insights)
