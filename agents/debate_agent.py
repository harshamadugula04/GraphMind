"""
agents/debate_agent.py
-----------------------
Agent 2 — Debate Agent

Responsibility:
  When a new claim enters the graph, find claims that might conflict with it,
  prompt the LLM to argue both sides, update confidence scores, and create
  SUPPORTS / CONTRADICTS edges in the graph.

This is what makes SEKG "self-evolving" — the graph's confidence values
shift as new evidence is debated against existing knowledge.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from config.settings import get_settings
from core.graph_client import get_graph_client
from core.llm_provider import get_provider
from core.models import (
    ClaimRelationship, ClaimStatus, DebateResult, RelationshipType,
)

logger = logging.getLogger(__name__)

_DEBATE_SYSTEM = """You are an impartial AI Safety research adjudicator.
Your task is to determine whether two claims support or contradict each other,
argue both sides rigorously, and output a structured verdict.
Return ONLY valid JSON — no preamble, no markdown.
"""

_DEBATE_PROMPT = """Adjudicate the relationship between these two claims about AI Safety:

CLAIM A: "{claim_a}"
CLAIM B: "{claim_b}"

Analyse:
1. Do these claims SUPPORT or CONTRADICT each other?
2. What is the strongest argument FOR each claim?
3. Given the debate, what adjusted confidence should each claim have?

Return this exact JSON:
{{
  "relationship": "SUPPORTS|CONTRADICTS",
  "strength": 0.0,
  "explanation": "One-sentence explanation of the relationship.",
  "argument_for_a": "Strongest argument supporting Claim A.",
  "argument_for_b": "Strongest argument supporting Claim B.",
  "claim_a_adjusted_confidence": 0.0,
  "claim_b_adjusted_confidence": 0.0
}}

Confidence rules:
- If claims SUPPORT each other strongly, both confidences increase slightly (max +0.1).
- If claims CONTRADICT each other, the weaker claim loses 0.05–0.15 confidence.
- Never go below 0.1 or above 0.95.
- strength is 0.0–1.0 indicating how strongly they relate.
"""


class DebateAgent:
    """Finds conflicting claims and conducts structured debates to update confidence."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.provider = get_provider()
        self.graph = get_graph_client()
        logger.info("DebateAgent initialised")

    def run_debates_for_claim(self, claim_id: str) -> list[DebateResult]:
        """
        Find claims related to `claim_id` and debate each pair.

        Args:
            claim_id: The newly inserted claim to debate.

        Returns:
            List of DebateResult objects (one per debate conducted).
        """
        claim = self.graph.get_claim(claim_id)
        if not claim:
            logger.warning("DebateAgent: claim %s not found", claim_id)
            return []

        related = self.graph.find_related_claims(claim_id, limit=5)
        if not related:
            logger.debug("DebateAgent: no related claims found for %s", claim_id)
            return []

        results = []
        for related_claim in related:
            try:
                result = self._debate_pair(claim, related_claim)
                results.append(result)
                self._apply_result(result)
            except Exception as exc:
                logger.error("Debate failed for pair (%s, %s): %s", claim_id, related_claim["id"], exc)

        logger.info("DebateAgent: %d debates completed for claim %s", len(results), claim_id)
        return results

    def _debate_pair(
        self,
        claim_a: dict[str, Any],
        claim_b: dict[str, Any],
    ) -> DebateResult:
        """Run one LLM debate between two claims."""
        prompt = _DEBATE_PROMPT.format(
            claim_a=claim_a["text"],
            claim_b=claim_b["text"],
        )

        raw = self.provider.generate_json(
            prompt=prompt,
            system=_DEBATE_SYSTEM,
            temperature=self.settings.debate_temperature,
            max_tokens=1024,
            retries=3,
        )

        rel_str = raw.get("relationship", "SUPPORTS")
        try:
            rel_type = RelationshipType(rel_str)
        except ValueError:
            rel_type = RelationshipType.SUPPORTS

        strength = float(raw.get("strength", 0.5))
        strength = max(0.0, min(1.0, strength))

        a_conf = float(raw.get("claim_a_adjusted_confidence", claim_a.get("confidence", 0.7)))
        b_conf = float(raw.get("claim_b_adjusted_confidence", claim_b.get("confidence", 0.7)))
        a_conf = max(0.1, min(0.95, a_conf))
        b_conf = max(0.1, min(0.95, b_conf))

        return DebateResult(
            debate_id=str(uuid.uuid4()),
            claim_a_id=claim_a["id"],
            claim_b_id=claim_b["id"],
            relationship=rel_type,
            strength=strength,
            explanation=str(raw.get("explanation", "")),
            claim_a_new_confidence=a_conf,
            claim_b_new_confidence=b_conf,
        )

    def _apply_result(self, result: DebateResult) -> None:
        """Write debate outcome back to the graph."""
        # Update confidence scores
        self.graph.update_claim_confidence(result.claim_a_id, result.claim_a_new_confidence)
        self.graph.update_claim_confidence(result.claim_b_id, result.claim_b_new_confidence)

        # Mark disputed claims
        if result.relationship == RelationshipType.CONTRADICTS and result.strength > 0.6:
            self.graph.update_claim_status(result.claim_b_id, ClaimStatus.DISPUTED.value)

        # Create the relationship edge
        rel = ClaimRelationship(
            from_claim_id=result.claim_a_id,
            to_claim_id=result.claim_b_id,
            relationship_type=result.relationship,
            strength=result.strength,
            explanation=result.explanation,
            debate_id=result.debate_id,
        )
        self.graph.create_claim_relationship(rel)
        logger.debug(
            "Debate applied: %s -[%s %.2f]-> %s",
            result.claim_a_id[:8], result.relationship.value,
            result.strength, result.claim_b_id[:8],
        )
