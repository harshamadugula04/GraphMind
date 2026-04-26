"""
agents/insight_synthesizer.py
-------------------------------
Agent 6 — Insight Synthesizer  (new, beyond original spec)

Responsibility:
  Periodically surveys the entire knowledge graph and produces high-level
  meta-insights:
  - What are the main areas of consensus?
  - Where are the key tensions and unresolved debates?
  - What open questions does the graph suggest?
  - What topics are most densely connected vs isolated?

This is the "wisdom layer" on top of raw claims — it turns a graph of
facts into actionable research intelligence.

Output: An InsightReport stored in Neo4j and returned to the dashboard.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from config.settings import get_settings
from core.graph_client import get_graph_client
from core.llm_provider import get_provider
from core.models import InsightReport

logger = logging.getLogger(__name__)

_SYNTHESIZER_SYSTEM = """You are a senior AI Safety research strategist with deep
expertise in synthesising large bodies of conflicting literature.
You identify patterns, tensions, and open questions across a field.
Return ONLY valid JSON.
"""

_SYNTHESIZER_PROMPT = """Analyse this snapshot of an AI Safety knowledge graph and
produce a high-level research intelligence report.

GRAPH STATISTICS:
{stats_block}

SAMPLE HIGH-CONFIDENCE CLAIMS:
{high_conf_claims}

SAMPLE CONTRADICTING CLAIM PAIRS:
{contradictions}

MOST ACTIVE TOPICS:
{topics}

Based on this data, synthesise:
1. A compelling one-sentence title for the current state of knowledge.
2. A 2-3 sentence executive summary.
3. The 3 most important tensions or unresolved debates.
4. The 3 clearest areas of emerging consensus.
5. The 5 most important open research questions the graph reveals.

Return:
{{
  "title": "...",
  "summary": "...",
  "key_tensions": ["tension 1", "tension 2", "tension 3"],
  "consensus_areas": ["consensus 1", "consensus 2", "consensus 3"],
  "open_questions": ["q1?", "q2?", "q3?", "q4?", "q5?"]
}}
"""


class InsightSynthesizerAgent:
    """Produces high-level meta-insights from the entire knowledge graph."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.provider = get_provider()
        self.graph = get_graph_client()
        logger.info("InsightSynthesizerAgent initialised")

    def synthesize(self) -> InsightReport:
        """
        Survey the graph and generate a fresh InsightReport.

        Returns:
            InsightReport with title, summary, tensions, consensus, open questions.
        """
        t0 = time.time()
        logger.info("InsightSynthesizer: starting synthesis")

        # ── Gather graph intelligence ─────────────────────────────────
        health = self.graph.get_health_report()
        stats_block = self._format_stats(health)
        high_conf_claims = self._get_high_confidence_claims()
        contradictions = self._get_contradiction_pairs()
        topics = self._get_top_topics()

        # ── If graph is empty, return a placeholder ───────────────────
        if health.total_claims < 3:
            return InsightReport(
                title="Knowledge Graph Initialising",
                summary="The graph contains too few claims to synthesise insights. Please ingest research text to begin.",
                key_tensions=["Insufficient data"],
                consensus_areas=["Insufficient data"],
                open_questions=["What research should be ingested first?"],
            )

        # ── LLM synthesis ─────────────────────────────────────────────
        prompt = _SYNTHESIZER_PROMPT.format(
            stats_block=stats_block,
            high_conf_claims=self._format_claims_list(high_conf_claims),
            contradictions=self._format_contradictions(contradictions),
            topics=", ".join(topics),
        )

        raw = self.provider.generate_json(
            prompt=prompt,
            system=_SYNTHESIZER_SYSTEM,
            temperature=0.5,
            max_tokens=1500,
            retries=3,
        )

        elapsed = round(time.time() - t0, 2)
        logger.info("InsightSynthesizer: synthesis complete in %.2fs", elapsed)

        return InsightReport(
            title=str(raw.get("title", "AI Safety Knowledge Synthesis")),
            summary=str(raw.get("summary", "")),
            key_tensions=raw.get("key_tensions", [])[:3],
            consensus_areas=raw.get("consensus_areas", [])[:3],
            open_questions=raw.get("open_questions", [])[:5],
        )

    # ------------------------------------------------------------------
    # Data gathering helpers
    # ------------------------------------------------------------------

    def _get_high_confidence_claims(self) -> list[dict[str, Any]]:
        """Fetch top 10 highest-confidence active claims."""
        with self.graph._session() as s:
            result = s.run(
                """
                MATCH (c:Claim)
                WHERE c.status = 'active' AND c.confidence >= 0.7
                RETURN c.text AS text, c.confidence AS confidence
                ORDER BY c.confidence DESC LIMIT 10
                """
            )
            return [dict(r) for r in result]

    def _get_contradiction_pairs(self) -> list[dict[str, Any]]:
        """Fetch pairs of claims connected by CONTRADICTS edges."""
        with self.graph._session() as s:
            result = s.run(
                """
                MATCH (a:Claim)-[r:CONTRADICTS]->(b:Claim)
                WHERE a.status <> 'retracted' AND b.status <> 'retracted'
                RETURN a.text AS claim_a, b.text AS claim_b,
                       r.strength AS strength
                ORDER BY r.strength DESC LIMIT 5
                """
            )
            return [dict(r) for r in result]

    def _get_top_topics(self) -> list[str]:
        """Get most populated topics in the graph."""
        with self.graph._session() as s:
            result = s.run(
                """
                MATCH (c:Claim)-[:BELONGS_TO]->(t:Topic)
                WHERE c.status = 'active'
                RETURN t.name AS name, count(c) AS claim_count
                ORDER BY claim_count DESC LIMIT 10
                """
            )
            return [r["name"] for r in result]

    # ------------------------------------------------------------------
    # Formatting helpers
    # ------------------------------------------------------------------

    def _format_stats(self, health: Any) -> str:
        return (
            f"Total claims: {health.total_claims} | "
            f"Active: {health.active_claims} | "
            f"Disputed: {health.disputed_claims} | "
            f"Avg confidence: {health.avg_confidence:.2f} | "
            f"Health score: {health.health_score:.2f}"
        )

    def _format_claims_list(self, claims: list[dict[str, Any]]) -> str:
        if not claims:
            return "None available."
        return "\n".join(
            f"- [{c['confidence']:.2f}] {c['text']}" for c in claims
        )

    def _format_contradictions(self, pairs: list[dict[str, Any]]) -> str:
        if not pairs:
            return "No contradictions detected yet."
        lines = []
        for p in pairs:
            lines.append(
                f"  A: {p['claim_a'][:80]}\n"
                f"  B: {p['claim_b'][:80]}\n"
                f"  Strength: {p['strength']:.2f}"
            )
        return "\n\n".join(lines)
