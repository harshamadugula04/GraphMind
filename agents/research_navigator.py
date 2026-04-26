"""
agents/research_navigator.py
-----------------------------
Agent 3 — Research Navigator

Responsibility:
  Takes a natural-language question, retrieves relevant claims from the graph
  using keyword matching and Cypher, feeds them to the LLM as context,
  and returns a sourced answer with citation trails and follow-up questions.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from config.settings import get_settings
from core.graph_client import get_graph_client
from core.llm_provider import get_provider
from core.models import QueryRequest, QueryResult

logger = logging.getLogger(__name__)

_NAVIGATOR_SYSTEM = """You are a world-class AI Safety research assistant with deep
expertise in alignment, interpretability, and AI governance.

You answer questions using ONLY the provided graph claims as evidence.
You cite specific claims in your answer using [Claim N] notation.
You are honest about uncertainty and disagreement between sources.
Return ONLY valid JSON.
"""

_NAVIGATOR_PROMPT = """Answer the following research question using the provided claims.

QUESTION: {question}

RELEVANT CLAIMS FROM KNOWLEDGE GRAPH:
{claims_block}

Instructions:
- Answer thoroughly but concisely using the claims as evidence.
- Mark each piece of evidence with [Claim N] where N is the claim number.
- Acknowledge contradictions or low-confidence claims explicitly.
- Generate 3 insightful follow-up questions the researcher might want to explore.

Return this exact JSON:
{{
  "answer": "Your detailed answer citing [Claim N] references.",
  "confidence_score": 0.0,
  "follow_up_questions": [
    "Follow-up question 1?",
    "Follow-up question 2?",
    "Follow-up question 3?"
  ]
}}
"""


class ResearchNavigatorAgent:
    """Answers research questions by reasoning over graph claims."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.provider = get_provider()
        self.graph = get_graph_client()
        logger.info("ResearchNavigatorAgent initialised")

    def answer(self, request: QueryRequest) -> QueryResult:
        """
        Full pipeline:
          1. Extract keywords from question
          2. Retrieve relevant claims from graph
          3. Build context block for LLM
          4. Generate answer with citations
          5. Return structured QueryResult

        Args:
            request: The question and search parameters.

        Returns:
            QueryResult with answer, citations, and follow-ups.
        """
        t0 = time.time()
        logger.info("Navigator: answering '%s'", request.question[:80])

        # ── Step 1: Retrieve relevant claims ─────────────────────────
        claims = self._retrieve_claims(request)
        if not claims:
            return QueryResult(
                question=request.question,
                answer="I couldn't find any relevant claims in the knowledge graph for this question. Please ingest some research text first.",
                supporting_claims=[],
                citation_trail=[],
                confidence_score=0.0,
                follow_up_questions=[
                    "What topics should I ingest first?",
                    "Can you rephrase the question?",
                    "What is currently in the knowledge graph?",
                ],
                processing_time_seconds=round(time.time() - t0, 2),
            )

        # ── Step 2: Build context block ───────────────────────────────
        claims_block = self._format_claims_block(claims)

        # ── Step 3: LLM reasoning ─────────────────────────────────────
        raw = self._call_llm(request.question, claims_block)

        answer_text = str(raw.get("answer", "Unable to generate an answer."))
        confidence = float(raw.get("confidence_score", 0.5))
        confidence = max(0.0, min(1.0, confidence))
        follow_ups = raw.get("follow_up_questions", [])[:3]

        # ── Step 4: Build citation trail ──────────────────────────────
        citation_trail = self._build_citation_trail(claims)

        elapsed = round(time.time() - t0, 2)
        logger.info("Navigator: answered in %.2fs using %d claims", elapsed, len(claims))

        return QueryResult(
            question=request.question,
            answer=answer_text,
            supporting_claims=[
                {
                    "id": c.get("id"),
                    "text": c.get("text"),
                    "confidence": c.get("confidence"),
                    "status": c.get("status"),
                    "claim_type": c.get("claim_type"),
                }
                for c in claims
            ],
            citation_trail=citation_trail,
            confidence_score=confidence,
            follow_up_questions=follow_ups,
            processing_time_seconds=elapsed,
        )

    def _retrieve_claims(self, request: QueryRequest) -> list[dict[str, Any]]:
        """Multi-strategy retrieval: keyword search + topic-based expansion."""
        # Extract meaningful keywords from the question
        keywords = self._extract_keywords(request.question)
        seen_ids: set[str] = set()
        claims: list[dict[str, Any]] = []

        for kw in keywords[:4]:   # top 4 keywords
            results = self.graph.search_claims(kw, limit=request.max_claims)
            for c in results:
                if c["id"] not in seen_ids:
                    if request.include_disputed or c.get("status") != "disputed":
                        seen_ids.add(c["id"])
                        claims.append(c)

        # Sort by confidence descending, take top N
        claims.sort(key=lambda x: x.get("confidence", 0.0), reverse=True)
        return claims[:request.max_claims]

    def _extract_keywords(self, question: str) -> list[str]:
        """Simple keyword extraction — no embeddings needed."""
        # Remove stop words and split on whitespace/punctuation
        import re
        stop_words = {
            "what", "how", "why", "when", "where", "who", "which", "is", "are",
            "the", "a", "an", "in", "of", "to", "for", "and", "or", "with",
            "does", "do", "can", "about", "tell", "me", "explain", "describe",
        }
        words = re.findall(r"\b[a-zA-Z]{3,}\b", question.lower())
        keywords = [w for w in words if w not in stop_words]
        # Deduplicate while preserving order
        seen: set[str] = set()
        unique = []
        for kw in keywords:
            if kw not in seen:
                seen.add(kw)
                unique.append(kw)
        return unique

    def _format_claims_block(self, claims: list[dict[str, Any]]) -> str:
        """Format claims as a numbered context block for the LLM."""
        lines = []
        for i, c in enumerate(claims, 1):
            conf = c.get("confidence", 0.5)
            status = c.get("status", "active")
            flag = " ⚠ DISPUTED" if status == "disputed" else ""
            lines.append(f"[Claim {i}] (confidence: {conf:.2f}{flag})\n{c['text']}")
        return "\n\n".join(lines)

    def _call_llm(self, question: str, claims_block: str) -> dict[str, Any]:
        """Call the LLM with the question and context."""
        prompt = _NAVIGATOR_PROMPT.format(
            question=question,
            claims_block=claims_block,
        )
        return self.provider.generate_json(
            prompt=prompt,
            system=_NAVIGATOR_SYSTEM,
            temperature=self.settings.navigator_temperature,
            max_tokens=1500,
            retries=3,
        )

    def _build_citation_trail(self, claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Build a citation trail showing where each claim came from."""
        trail = []
        for c in claims:
            trail.append({
                "claim_id": c.get("id"),
                "claim_text": c.get("text", "")[:100],
                "confidence": c.get("confidence"),
                "status": c.get("status"),
            })
        return trail
