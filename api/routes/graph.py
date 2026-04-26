"""api/routes/graph.py"""
import logging
from typing import Any
from fastapi import APIRouter, HTTPException, Query
from core.graph_client import get_graph_client

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/")
async def get_graph(
    limit: int = Query(default=80, ge=1, le=500),
    include_disputed: bool = Query(default=True),
) -> dict[str, Any]:
    """Return graph nodes and edges for 3D visualisation."""
    try:
        return get_graph_client().get_graph_data(
            limit_claims=limit,
            include_disputed=include_disputed,
        )
    except Exception as exc:
        logger.error("Graph fetch failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/search")
async def search_claims(
    q: str = Query(..., min_length=2),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[dict[str, Any]]:
    """Keyword search across claim texts."""
    try:
        return get_graph_client().search_claims(q, limit=limit)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/related/{claim_id}")
async def get_related_claims(claim_id: str) -> list[dict]:
    """Get claims related to a given claim by shared topics/entities."""
    try:
        return get_graph_client().find_related_claims(claim_id, limit=8)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
