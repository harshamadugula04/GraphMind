"""api/routes/query.py"""
import logging
from fastapi import APIRouter, HTTPException
from agents.research_navigator import ResearchNavigatorAgent
from agents.insight_synthesizer import InsightSynthesizerAgent
from core.models import QueryRequest, QueryResult, InsightReport

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/", response_model=QueryResult)
async def ask_question(request: QueryRequest) -> QueryResult:
    """Answer a research question using the knowledge graph."""
    try:
        agent = ResearchNavigatorAgent()
        return agent.answer(request)
    except Exception as exc:
        logger.error("Query failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/insights", response_model=InsightReport)
async def get_insights() -> InsightReport:
    """Generate high-level insights from the knowledge graph."""
    try:
        agent = InsightSynthesizerAgent()
        return agent.synthesize()
    except Exception as exc:
        logger.error("Insights failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))
