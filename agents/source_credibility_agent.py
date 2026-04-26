"""
agents/source_credibility_agent.py
------------------------------------
Agent 5 — Source Credibility Agent  (new, beyond original spec)

Responsibility:
  Before claims from a source are ingested, evaluate the source's credibility
  based on its metadata (type, author, url domain, date).
  Outputs a credibility_score (0.0–1.0) that is stored on the Source node
  and propagates to influence claim confidence during extraction.

Why this matters:
  A claim from a peer-reviewed paper should have higher initial confidence
  than a claim from an anonymous blog post.  This agent encodes that judgement
  automatically without any manual curation.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from config.settings import get_settings
from core.llm_provider import get_provider
from core.models import Source, SourceType

logger = logging.getLogger(__name__)

_CREDIBILITY_SYSTEM = """You are an expert evaluator of AI Safety research sources.
Score the credibility of a source based on its metadata.
Return ONLY valid JSON.
"""

_CREDIBILITY_PROMPT = """Evaluate the credibility of this research source for the domain
of AI Safety and Alignment research.

SOURCE METADATA:
- Title: {title}
- Type: {source_type}
- Author: {author}
- Date: {date}
- URL domain: {url_domain}

Scoring criteria:
- peer-reviewed papers / textbooks = 0.85–0.95
- reputable AI labs (DeepMind, Anthropic, OpenAI, ARC, MIRI) = 0.80–0.90
- known researchers in the field = 0.75–0.85
- major news outlets / reputable blogs = 0.60–0.75
- unknown sources / no metadata = 0.40–0.55
- preprints (arxiv) = 0.70–0.80

Return:
{{
  "credibility_score": 0.0,
  "reasoning": "One sentence explaining the score.",
  "credibility_tier": "high|medium|low"
}}
"""


class SourceCredibilityAgent:
    """Evaluates and assigns credibility scores to research sources."""

    # High-credibility domains — rule-based fast path before LLM
    _TRUSTED_DOMAINS = {
        "arxiv.org": 0.78,
        "openai.com": 0.85,
        "anthropic.com": 0.88,
        "deepmind.com": 0.87,
        "alignmentforum.org": 0.80,
        "lesswrong.com": 0.72,
        "miri.org": 0.82,
        "nature.com": 0.92,
        "science.org": 0.93,
        "acm.org": 0.88,
        "ieee.org": 0.88,
    }

    def __init__(self) -> None:
        self.settings = get_settings()
        self.provider = get_provider()
        logger.info("SourceCredibilityAgent initialised")

    def evaluate(self, source: Source) -> Source:
        """
        Evaluate the source and return an updated Source with credibility_score set.

        Args:
            source: Source object (may have credibility_score=0.7 default).

        Returns:
            Updated Source with an accurate credibility_score.
        """
        # Rule-based fast path: known domains
        if source.url:
            domain = self._extract_domain(source.url)
            if domain in self._TRUSTED_DOMAINS:
                score = self._TRUSTED_DOMAINS[domain]
                logger.debug("SourceCredibility: domain fast-path %s → %.2f", domain, score)
                source.credibility_score = score
                return source

        # Type-based fast path
        type_scores: dict[SourceType, float] = {
            SourceType.PAPER: 0.82,
            SourceType.TEXTBOOK: 0.88,
            SourceType.ARTICLE: 0.65,
            SourceType.USER_INPUT: 0.50,
        }
        base_score = type_scores.get(source.source_type, 0.60)

        # LLM evaluation for nuanced scoring
        try:
            score = self._call_llm(source, base_score)
        except Exception as exc:
            logger.warning("SourceCredibility LLM call failed, using base score: %s", exc)
            score = base_score

        source.credibility_score = round(max(0.1, min(0.99, score)), 3)
        logger.info(
            "SourceCredibility: '%s' scored %.3f", source.title[:50], source.credibility_score
        )
        return source

    def _call_llm(self, source: Source, base_score: float) -> float:
        """Use LLM to refine the credibility score."""
        url_domain = self._extract_domain(source.url or "")
        prompt = _CREDIBILITY_PROMPT.format(
            title=source.title,
            source_type=source.source_type.value,
            author=source.author or "Unknown",
            date=source.date or "Unknown",
            url_domain=url_domain or "Unknown",
        )
        raw: dict[str, Any] = self.provider.generate_json(
            prompt=prompt,
            system=_CREDIBILITY_SYSTEM,
            temperature=0.1,
            retries=2,
        )
        score = float(raw.get("credibility_score", base_score))
        return score

    def _extract_domain(self, url: str) -> str:
        """Extract the domain from a URL string."""
        if not url:
            return ""
        match = re.search(r"(?:https?://)?(?:www\.)?([^/\s]+)", url)
        return match.group(1).lower() if match else ""

    def adjust_claim_confidences(
        self,
        claims_data: list[dict[str, Any]],
        source_credibility: float,
    ) -> list[dict[str, Any]]:
        """
        Scale claim confidences by source credibility.

        A claim with confidence 0.9 from a source with credibility 0.5
        should be treated as ~0.72, not 0.9.

        Formula: adjusted = claim_confidence * (0.5 + 0.5 * source_credibility)
        This means even a fully untrustworthy source (0.0) only halves confidence.
        """
        for claim in claims_data:
            original = float(claim.get("confidence", 0.7))
            adjusted = original * (0.5 + 0.5 * source_credibility)
            claim["confidence"] = round(max(0.1, min(0.95, adjusted)), 3)
        return claims_data
