"""api/routes/health_routes.py"""
import logging
from fastapi import APIRouter, HTTPException
from agents.graph_gardener import GraphGardenerAgent
from core.models import GraphHealthReport

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/", response_model=GraphHealthReport)
async def get_health() -> GraphHealthReport:
    """Return current graph health metrics."""
    try:
        return GraphGardenerAgent().get_health()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/maintain")
async def run_maintenance() -> dict:
    """Trigger a full graph maintenance pass (merge duplicates, prune orphans)."""
    try:
        return GraphGardenerAgent().run_full_maintenance()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
