"""
core/models.py
--------------
Pydantic models representing every entity in the SEKG system.
These are the single source of truth for data shapes — used by agents,
API routes, and the graph client alike.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


# ======================================================================
# Enumerations
# ======================================================================

class ClaimType(str, Enum):
    FACTUAL = "factual"
    CAUSAL = "causal"
    COMPARATIVE = "comparative"
    DEFINITIONAL = "definitional"


class ClaimStatus(str, Enum):
    ACTIVE = "active"
    DISPUTED = "disputed"
    SUPERSEDED = "superseded"
    RETRACTED = "retracted"


class SourceType(str, Enum):
    PAPER = "paper"
    ARTICLE = "article"
    TEXTBOOK = "textbook"
    USER_INPUT = "user_input"


class EntityType(str, Enum):
    MODEL = "model"
    TECHNIQUE = "technique"
    PERSON = "person"
    ORG = "org"
    CONCEPT = "concept"


class RelationshipType(str, Enum):
    SUPPORTS = "SUPPORTS"
    CONTRADICTS = "CONTRADICTS"
    REFINES = "REFINES"
    PREREQUISITE_OF = "PREREQUISITE_OF"
    REVISED_BY = "REVISED_BY"
    MENTIONS = "MENTIONS"
    BELONGS_TO = "BELONGS_TO"


# ======================================================================
# Node models
# ======================================================================

class Claim(BaseModel):
    """A single extractable knowledge unit."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    text: str
    claim_type: ClaimType = ClaimType.FACTUAL
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    status: ClaimStatus = ClaimStatus.ACTIVE
    extraction_date: datetime = Field(default_factory=datetime.utcnow)
    last_debated: Optional[datetime] = None
    debate_count: int = 0
    source_id: Optional[str] = None


class Source(BaseModel):
    """Origin of one or more claims."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    source_type: SourceType = SourceType.USER_INPUT
    author: Optional[str] = None
    date: Optional[str] = None
    url: Optional[str] = None
    credibility_score: float = Field(default=0.7, ge=0.0, le=1.0)


class Topic(BaseModel):
    """A normalised research topic."""
    name: str          # lowercase, unique
    description: Optional[str] = None


class Entity(BaseModel):
    """A named entity mentioned in claims."""
    name: str          # normalised, unique
    entity_type: EntityType = EntityType.CONCEPT


# ======================================================================
# Edge / relationship models
# ======================================================================

class ClaimRelationship(BaseModel):
    """An edge between two claims."""
    from_claim_id: str
    to_claim_id: str
    relationship_type: RelationshipType
    strength: float = Field(default=0.5, ge=0.0, le=1.0)
    explanation: str = ""
    debate_id: Optional[str] = None


# ======================================================================
# Agent input / output models
# ======================================================================

class IngestRequest(BaseModel):
    """Payload sent to the ingest endpoint."""
    text: str = Field(..., min_length=10)
    source: Source
    run_debate: bool = True


class IngestResult(BaseModel):
    """Result returned after ingesting a document."""
    source_id: str
    claims_extracted: int
    claims_stored: int
    debates_triggered: int
    topics: list[str]
    entities: list[str]
    processing_time_seconds: float


class DebateResult(BaseModel):
    """Outcome of a single debate between two claims."""
    debate_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    claim_a_id: str
    claim_b_id: str
    relationship: RelationshipType
    strength: float
    explanation: str
    claim_a_new_confidence: float
    claim_b_new_confidence: float


class QueryRequest(BaseModel):
    """A question posed to the Research Navigator."""
    question: str = Field(..., min_length=3)
    max_claims: int = Field(default=10, ge=1, le=50)
    include_disputed: bool = False


class QueryResult(BaseModel):
    """Answer returned by the Research Navigator."""
    question: str
    answer: str
    supporting_claims: list[dict[str, Any]]
    citation_trail: list[dict[str, Any]]
    confidence_score: float
    follow_up_questions: list[str]
    processing_time_seconds: float


class GraphHealthReport(BaseModel):
    """Summary statistics about graph quality."""
    total_claims: int
    active_claims: int
    disputed_claims: int
    total_sources: int
    total_topics: int
    total_entities: int
    total_relationships: int
    avg_confidence: float
    orphan_claims: int
    duplicate_clusters: int
    health_score: float          # 0.0 – 1.0
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class ExtractionOutput(BaseModel):
    """Structured JSON the LLM returns during claim extraction."""
    claims: list[dict[str, Any]]
    topics: list[str]
    entities: list[dict[str, Any]]
    relationships: list[dict[str, Any]]


class InsightReport(BaseModel):
    """High-level synthesis produced by the Insight Synthesizer."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    summary: str
    key_tensions: list[str]
    consensus_areas: list[str]
    open_questions: list[str]
    generated_at: datetime = Field(default_factory=datetime.utcnow)
