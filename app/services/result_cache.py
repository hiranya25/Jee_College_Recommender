"""Lightweight in-memory cache for recommendation results, keyed by result_id.

The /api/compare endpoint needs to look up specific recommendation rows by
the result_id the client received from a prior /api/recommendations call.
Since this is a stateless rule-based portal (no user accounts, no database
requirement in the spec), a simple bounded in-memory cache is sufficient -
it's cleared on restart and evicts oldest entries once it grows large,
which is the right tradeoff for a deployable-but-simple reference project.

For a production deployment with multiple server replicas, this would need
to move to a shared store (Redis, etc.) - noted in the README's
architecture/scaling section.
"""
from __future__ import annotations

import threading
from collections import OrderedDict

from app.models.schemas import RecommendationResult

_MAX_CACHE_ENTRIES = 5000

_cache: "OrderedDict[str, RecommendationResult]" = OrderedDict()
_lock = threading.Lock()


def store_results(results: list[RecommendationResult]) -> None:
    """Cache a batch of recommendation results by their result_id."""
    with _lock:
        for r in results:
            _cache[r.result_id] = r
            _cache.move_to_end(r.result_id)
        while len(_cache) > _MAX_CACHE_ENTRIES:
            _cache.popitem(last=False)


def get_results(result_ids: list[str]) -> list[RecommendationResult]:
    """Fetch cached results by id, preserving the requested order. IDs that
    aren't found (e.g. expired from cache, or never generated) are silently
    skipped rather than raising - the caller decides how to handle a partial
    or empty match.
    """
    with _lock:
        return [_cache[rid] for rid in result_ids if rid in _cache]
