"""
agents/graph_gardener.py
-------------------------
Agent 4 — Graph Gardener

Responsibility:
  Maintains graph quality over time:
  - Merges duplicate/near-duplicate claims
  - Prunes low-confidence orphan claims
  - Computes and logs health metrics
  - Marks stale superseded claims

Runs periodically (or on demand via the health dashboard).
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from config.settings import get_settings
from core.graph_client import get_graph_client
from core.llm_provider import get_provider
from core.models import GraphHealthReport

logger = logging.getLogger(__name__)

_DEDUP_SYSTEM = """You are a semantic deduplication engine for a knowledge graph.
Determine whether two claims express the same core idea and should be merged.
Return ONLY valid JSON.
"""

_DEDUP_PROMPT = """Are these two claims semantically equivalent (same core meaning)?

CLAIM A: "{claim_a}"
CLAIM B: "{claim_b}"

Return:
{{
  "are_duplicates": true | false,
  "similarity_score": 0.0,
  "reason": "Brief explanation."
}}
"""


class GraphGardenerAgent:
    """Cleans and maintains the knowledge graph health."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.provider = get_provider()
        self.graph = get_graph_client()
        logger.info("GraphGardenerAgent initialised")

    def run_full_maintenance(self) -> dict[str, Any]:
        """
        Run all maintenance tasks and return a summary report.

        Returns:
            Dict with counts of actions taken and health report.
        """
        logger.info("GraphGardener: starting full maintenance pass")
        summary: dict[str, Any] = {}

        summary["orphans_pruned"] = self._prune_orphans()
        summary["duplicates_merged"] = self._merge_duplicates()
        summary["stale_claims_marked"] = self._mark_stale_claims()

        health = self.graph.get_health_report()
        summary["health_report"] = health.model_dump()

        logger.info("GraphGardener: maintenance complete — %s", summary)
        return summary

    def get_health(self) -> GraphHealthReport:
        """Return current graph health without running maintenance."""
        return self.graph.get_health_report()

    # ------------------------------------------------------------------
    # Private maintenance tasks
    # ------------------------------------------------------------------

    def _prune_orphans(self) -> int:
        """
        Retract claims that:
        - Have no relationships
        - Have confidence below the minimum threshold
        - Are older than MAX_ORPHAN_AGE_DAYS
        """
        cutoff = (
            datetime.utcnow() - timedelta(days=self.settings.max_orphan_age_days)
        ).isoformat()

        with self.graph._session() as s:
            result = s.run(
                """
                MATCH (c:Claim)
                WHERE NOT (c)-[]-()
                  AND c.confidence < $min_conf
                  AND c.extraction_date < $cutoff
                  AND c.status = 'active'
                SET c.status = 'retracted'
                RETURN count(c) AS pruned
                """,
                min_conf=self.settings.min_confidence_threshold,
                cutoff=cutoff,
            )
            count = result.single()["pruned"]

        logger.info("GraphGardener: pruned %d orphan claims", count)
        return count

    def _merge_duplicates(self) -> int:
        """
        Find pairs of claims that are likely duplicates using LLM comparison.
        For each confirmed duplicate pair, point all edges from the weaker claim
        to the stronger one, then retract the weaker.

        Uses a sample of claim pairs to avoid O(n²) LLM calls.
        """
        # Fetch a sample of active claims for comparison
        with self.graph._session() as s:
            result = s.run(
                """
                MATCH (c:Claim)
                WHERE c.status = 'active'
                RETURN c.id AS id, c.text AS text, c.confidence AS confidence
                ORDER BY c.extraction_date DESC LIMIT 50
                """
            )
            claims = list(result)

        merged = 0
        processed_pairs: set[frozenset] = set()

        for i, ca in enumerate(claims):
            for cb in claims[i + 1:]:
                pair = frozenset([ca["id"], cb["id"]])
                if pair in processed_pairs:
                    continue
                processed_pairs.add(pair)

                # Quick text similarity check before calling LLM
                if not self._rough_similar(ca["text"], cb["text"]):
                    continue

                try:
                    if self._is_duplicate(ca["text"], cb["text"]):
                        # Keep higher confidence claim
                        keep_id = ca["id"] if ca["confidence"] >= cb["confidence"] else cb["id"]
                        drop_id = cb["id"] if keep_id == ca["id"] else ca["id"]
                        self._merge_pair(keep_id, drop_id)
                        merged += 1
                except Exception as exc:
                    logger.warning("Dedup LLM call failed: %s", exc)

        logger.info("GraphGardener: merged %d duplicate claim pairs", merged)
        return merged

    def _mark_stale_claims(self) -> int:
        """
        Mark claims as 'superseded' if a newer, higher-confidence claim in the
        same topic area exists and directly REFINES or REVISED_BY relationship exists.
        """
        with self.graph._session() as s:
            result = s.run(
                """
                MATCH (old:Claim)-[:REVISED_BY|REFINES]->(new:Claim)
                WHERE old.confidence < new.confidence
                  AND old.status = 'active'
                SET old.status = 'superseded'
                RETURN count(old) AS marked
                """
            )
            count = result.single()["marked"]

        logger.info("GraphGardener: marked %d claims as superseded", count)
        return count

    def _rough_similar(self, text_a: str, text_b: str) -> bool:
        """
        Fast heuristic: share at least 3 significant words.
        Used to filter pairs before spending an LLM call.
        """
        stop = {"the", "a", "an", "is", "are", "in", "of", "to", "that", "this"}
        words_a = {w.lower() for w in text_a.split() if w.lower() not in stop and len(w) > 3}
        words_b = {w.lower() for w in text_b.split() if w.lower() not in stop and len(w) > 3}
        return len(words_a & words_b) >= 3

    def _is_duplicate(self, text_a: str, text_b: str) -> bool:
        """Use LLM to confirm whether two claims are semantic duplicates."""
        prompt = _DEDUP_PROMPT.format(claim_a=text_a[:300], claim_b=text_b[:300])
        result = self.provider.generate_json(
            prompt=prompt,
            system=_DEDUP_SYSTEM,
            temperature=self.settings.gardener_temperature,
            retries=2,
        )
        similarity = float(result.get("similarity_score", 0.0))
        return (
            result.get("are_duplicates", False)
            and similarity >= self.settings.merge_similarity_threshold
        )

    def _merge_pair(self, keep_id: str, drop_id: str) -> None:
        """
        Re-point all edges from `drop_id` to `keep_id`, then retract `drop_id`.
        """
        with self.graph._session() as s:
            # Re-point incoming edges
            s.run(
                """
                MATCH (x)-[r]->(drop:Claim {id: $drop_id})
                WHERE NOT x.id = $keep_id
                MATCH (keep:Claim {id: $keep_id})
                MERGE (x)-[:SUPPORTS]->(keep)
                DELETE r
                """,
                drop_id=drop_id, keep_id=keep_id,
            )
            # Retract the duplicate
            s.run(
                "MATCH (c:Claim {id: $id}) SET c.status = 'retracted'",
                id=drop_id,
            )
        logger.debug("Merged claim %s into %s", drop_id[:8], keep_id[:8])
