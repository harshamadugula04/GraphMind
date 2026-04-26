"""
agents/claim_extractor.py
--------------------------
Agent 1 — Claim Extractor

Responsibility:
  Takes raw research text + source metadata, asks the LLM to extract
  structured claims, then persists everything to Neo4j.

Output:
  A list of Claim objects stored in the graph, linked to topics, entities,
  and the originating Source.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from config.settings import get_settings
from core.graph_client import get_graph_client
from core.llm_provider import get_provider
from core.models import (
    Claim, ClaimType, Entity, EntityType,
    IngestResult, Source, Topic,
)

logger = logging.getLogger(__name__)

def _get_extraction_system() -> str:
    """Build system prompt using the currently active domain."""
    try:
        from api.routes.debug import get_active_domain
        domain = get_active_domain()
    except Exception:
        domain = get_settings().research_domain
    return f"""You are a precision knowledge extraction engine specialising in
{domain} research. Your job is to extract every falsifiable, meaningful
claim from the provided text and return ONLY valid JSON.

Rules:
- A claim is a single, self-contained statement that can be true or false.
- Confidence is how certain the text is about the claim (0.0-1.0).
- claim_type must be one of: factual, causal, comparative, definitional.
- Normalise entity names to lowercase (e.g. proper nouns stay as-is).
- Topics must be 1-4 word phrases, lowercase.
- Do NOT invent claims not present in the text.
- Return ONLY the JSON object - no preamble, no explanation.
"""

_EXTRACTION_PROMPT = """Extract all claims from the following research text.

TEXT:
\"\"\"
{text}
\"\"\"

Return this exact JSON structure:
{{
  "claims": [
    {{
      "text": "The full claim as a single sentence.",
      "claim_type": "factual|causal|comparative|definitional",
      "confidence": 0.0
    }}
  ],
  "topics": ["topic1", "topic2"],
  "entities": [
    {{"name": "EntityName", "entity_type": "model|technique|person|org|concept"}}
  ],
  "relationships": [
    {{
      "from_claim_index": 0,
      "to_claim_index": 1,
      "relationship_type": "SUPPORTS|CONTRADICTS|REFINES",
      "strength": 0.7,
      "explanation": "Brief reason"
    }}
  ]
}}"""


class ClaimExtractorAgent:
    """Extracts structured claims from raw text and persists them to the graph."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.provider = get_provider()
        self.graph = get_graph_client()
        logger.info("ClaimExtractorAgent initialised")

    def extract_and_store(self, text: str, source: Source) -> IngestResult:
        """
        Full pipeline:
          1. Call LLM to extract structured knowledge
          2. Persist source, claims, topics, entities
          3. Create intra-document relationships
          4. Return a summary IngestResult

        Args:
            text:   Raw research text (any length).
            source: Metadata about where the text came from.

        Returns:
            IngestResult with counts and extracted metadata.
        """
        t0 = time.time()
        logger.info("ClaimExtractor: processing %d chars from '%s'", len(text), source.title)

        # ── Step 1: LLM extraction ────────────────────────────────────
        extraction = self._call_llm(text)

        raw_claims: list[dict[str, Any]] = extraction.get("claims", [])
        raw_topics: list[str] = extraction.get("topics", [])
        raw_entities: list[dict[str, Any]] = extraction.get("entities", [])
        raw_rels: list[dict[str, Any]] = extraction.get("relationships", [])

        # ── Step 2: Persist source ────────────────────────────────────
        self.graph.upsert_source(source)

        # ── Step 3: Persist topics ────────────────────────────────────
        topic_names = []
        for t in raw_topics:
            name = t.strip().lower()
            if name:
                self.graph.upsert_topic(Topic(name=name))
                topic_names.append(name)

        # ── Step 4: Persist entities ──────────────────────────────────
        entity_names = []
        for e in raw_entities:
            name = str(e.get("name", "")).strip()
            etype = e.get("entity_type", "concept")
            if name:
                try:
                    et = EntityType(etype)
                except ValueError:
                    et = EntityType.CONCEPT
                self.graph.upsert_entity(Entity(name=name.lower(), entity_type=et))
                entity_names.append(name.lower())

        # ── Step 5: Persist claims ────────────────────────────────────
        stored_claims: list[Claim] = []
        for raw in raw_claims:
            text_val = str(raw.get("text", "")).strip()
            if not text_val:
                continue

            ctype_str = raw.get("claim_type", "factual")
            try:
                ctype = ClaimType(ctype_str)
            except ValueError:
                ctype = ClaimType.FACTUAL

            confidence = float(raw.get("confidence", 0.7))
            confidence = max(0.0, min(1.0, confidence))

            claim = Claim(
                text=text_val,
                claim_type=ctype,
                confidence=confidence,
                source_id=source.id,
            )
            self.graph.upsert_claim(claim)

            # Link to all topics
            for tname in topic_names:
                self.graph.link_claim_to_topic(claim.id, tname)

            # Link to all entities
            for ename in entity_names:
                self.graph.link_claim_to_entity(claim.id, ename)

            stored_claims.append(claim)

        # ── Step 6: Intra-document relationships ──────────────────────
        for rel in raw_rels:
            from_idx = int(rel.get("from_claim_index", -1))
            to_idx = int(rel.get("to_claim_index", -1))
            if 0 <= from_idx < len(stored_claims) and 0 <= to_idx < len(stored_claims):
                from core.models import ClaimRelationship, RelationshipType
                rel_type_str = rel.get("relationship_type", "SUPPORTS")
                try:
                    rel_type = RelationshipType(rel_type_str)
                except ValueError:
                    rel_type = RelationshipType.SUPPORTS

                cr = ClaimRelationship(
                    from_claim_id=stored_claims[from_idx].id,
                    to_claim_id=stored_claims[to_idx].id,
                    relationship_type=rel_type,
                    strength=float(rel.get("strength", 0.5)),
                    explanation=str(rel.get("explanation", "")),
                )
                self.graph.create_claim_relationship(cr)

        elapsed = round(time.time() - t0, 2)
        logger.info(
            "ClaimExtractor done: %d claims extracted, %d stored in %.2fs",
            len(raw_claims), len(stored_claims), elapsed,
        )

        return IngestResult(
            source_id=source.id,
            claims_extracted=len(raw_claims),
            claims_stored=len(stored_claims),
            debates_triggered=0,
            topics=topic_names,
            entities=entity_names,
            processing_time_seconds=elapsed,
        )

    def _call_llm(self, text: str) -> dict[str, Any]:
        """Call the LLM and return the parsed extraction dict."""
        # Truncate very long texts to fit in context
        max_chars = 6000
        if len(text) > max_chars:
            logger.warning("Text truncated from %d to %d chars", len(text), max_chars)
            text = text[:max_chars] + "\n[... text truncated ...]"

        prompt = _EXTRACTION_PROMPT.format(text=text)
        return self.provider.generate_json(
            prompt=prompt,
            system=_get_extraction_system(),
            temperature=self.settings.extraction_temperature,
            max_tokens=2048,
            retries=3,
        )
