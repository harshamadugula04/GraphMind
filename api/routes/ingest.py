"""api/routes/ingest.py — Document ingestion endpoints."""
import logging
import asyncio
from fastapi import APIRouter, HTTPException, BackgroundTasks
from agents.claim_extractor import ClaimExtractorAgent
from agents.debate_agent import DebateAgent
from agents.source_credibility_agent import SourceCredibilityAgent
from core.models import IngestRequest, IngestResult

router = APIRouter()
logger = logging.getLogger(__name__)


def run_debates_background(claim_ids: list):
    """Run debates in background after ingest returns."""
    try:
        debate_agent = DebateAgent()
        for claim_id in claim_ids[:3]:  # limit to 3 debates max
            debate_agent.run_debates_for_claim(claim_id)
        logger.info("Background debates complete for %d claims", len(claim_ids))
    except Exception as exc:
        logger.error("Background debate error: %s", exc)


@router.post("/", response_model=IngestResult)
async def ingest_document(
    request: IngestRequest,
    background_tasks: BackgroundTasks,
) -> IngestResult:
    """
    Ingest a research text.
    Extraction is synchronous (fast).
    Debates run in the background so the response returns quickly.
    """
    try:
        # Agent 5: Score source credibility
        cred_agent = SourceCredibilityAgent()
        request.source = cred_agent.evaluate(request.source)

        # Agent 1: Extract and store (fast — single LLM call)
        extractor = ClaimExtractorAgent()
        result = extractor.extract_and_store(request.text, request.source)

        # Agent 2: Debate runs in background — doesn't block response
        if request.run_debate and result.claims_stored > 0:
            from core.graph_client import get_graph_client
            graph = get_graph_client()
            recent = graph.search_claims("", limit=result.claims_stored)
            claim_ids = [c["id"] for c in recent[:5]]
            background_tasks.add_task(run_debates_background, claim_ids)
            result.debates_triggered = len(claim_ids)

        return result

    except Exception as exc:
        logger.error("Ingest failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))
