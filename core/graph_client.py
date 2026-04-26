"""
core/graph_client.py
--------------------
All Neo4j interactions live here.  No other module runs Cypher directly.

Pattern:
  - Each public method opens a session, runs its query, closes the session.
  - All node/relationship creation uses MERGE to stay idempotent.
  - Parameters are always passed as keyword args — never string-interpolated.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Any, Generator, Optional

from neo4j import GraphDatabase, Driver, Session
from neo4j.exceptions import ServiceUnavailable, Neo4jError

from config.settings import get_settings
from core.models import (
    Claim, Source, Topic, Entity,
    ClaimRelationship, GraphHealthReport,
)

logger = logging.getLogger(__name__)


class GraphClient:
    """Thin wrapper around the Neo4j driver with domain-level helpers."""

    def __init__(self) -> None:
        s = get_settings()
        self._driver: Driver = GraphDatabase.driver(
            s.neo4j_uri,
            auth=(s.neo4j_user, s.neo4j_password),
        )
        logger.info("GraphClient connected to %s", s.neo4j_uri)

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    def close(self) -> None:
        self._driver.close()

    @contextmanager
    def _session(self, database: str = None) -> Generator[Session, None, None]:
        """Yield a Neo4j session against the active workspace database."""
        if database is None:
            # Import here to avoid circular imports
            try:
                from api.routes.debug import get_active_db
                database = get_active_db()
            except Exception:
                database = "neo4j"
        session = self._driver.session(database=database)
        try:
            yield session
        finally:
            session.close()

    def health_check(self) -> bool:
        """Return True if Neo4j is reachable."""
        try:
            with self._session() as s:
                s.run("RETURN 1")
            return True
        except (ServiceUnavailable, Exception) as exc:
            logger.error("Neo4j health check failed: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Schema setup
    # ------------------------------------------------------------------

    def ensure_schema(self) -> None:
        """
        Create constraints and indexes.
        Safe to call on startup — uses CREATE CONSTRAINT IF NOT EXISTS.
        """
        constraints = [
            "CREATE CONSTRAINT claim_id IF NOT EXISTS FOR (c:Claim) REQUIRE c.id IS UNIQUE",
            "CREATE CONSTRAINT source_id IF NOT EXISTS FOR (s:Source) REQUIRE s.id IS UNIQUE",
            "CREATE CONSTRAINT topic_name IF NOT EXISTS FOR (t:Topic) REQUIRE t.name IS UNIQUE",
            "CREATE CONSTRAINT entity_name IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE",
        ]
        indexes = [
            "CREATE INDEX claim_status IF NOT EXISTS FOR (c:Claim) ON (c.status)",
            "CREATE INDEX claim_confidence IF NOT EXISTS FOR (c:Claim) ON (c.confidence)",
            "CREATE INDEX claim_type IF NOT EXISTS FOR (c:Claim) ON (c.claim_type)",
        ]
        with self._session() as s:
            for stmt in constraints + indexes:
                try:
                    s.run(stmt)
                except Neo4jError as exc:
                    logger.warning("Schema statement skipped (%s): %s", exc.code, stmt[:60])
        logger.info("Graph schema ensured")

    # ------------------------------------------------------------------
    # Source operations
    # ------------------------------------------------------------------

    def upsert_source(self, source: Source) -> str:
        """Merge a Source node; return its id."""
        with self._session() as s:
            s.run(
                """
                MERGE (src:Source {id: $id})
                SET src.title            = $title,
                    src.source_type      = $source_type,
                    src.author           = $author,
                    src.date             = $date,
                    src.url              = $url,
                    src.credibility_score = $credibility_score
                """,
                id=source.id,
                title=source.title,
                source_type=source.source_type.value,
                author=source.author or "",
                date=source.date or "",
                url=source.url or "",
                credibility_score=source.credibility_score,
            )
        logger.debug("Upserted source %s", source.id)
        return source.id

    # ------------------------------------------------------------------
    # Claim operations
    # ------------------------------------------------------------------

    def upsert_claim(self, claim: Claim) -> str:
        """Merge a Claim node; return its id."""
        with self._session() as s:
            s.run(
                """
                MERGE (c:Claim {id: $id})
                SET c.text            = $text,
                    c.claim_type      = $claim_type,
                    c.confidence      = $confidence,
                    c.status          = $status,
                    c.extraction_date = $extraction_date,
                    c.last_debated    = $last_debated,
                    c.debate_count    = $debate_count
                """,
                id=claim.id,
                text=claim.text,
                claim_type=claim.claim_type.value,
                confidence=claim.confidence,
                status=claim.status.value,
                extraction_date=claim.extraction_date.isoformat(),
                last_debated=claim.last_debated.isoformat() if claim.last_debated else None,
                debate_count=claim.debate_count,
            )
            # Link to source if provided
            if claim.source_id:
                s.run(
                    """
                    MATCH (c:Claim {id: $claim_id})
                    MATCH (src:Source {id: $source_id})
                    MERGE (c)-[:FROM_SOURCE]->(src)
                    """,
                    claim_id=claim.id,
                    source_id=claim.source_id,
                )
        logger.debug("Upserted claim %s", claim.id)
        return claim.id

    def get_claim(self, claim_id: str) -> Optional[dict[str, Any]]:
        """Fetch a single claim by id."""
        with self._session() as s:
            result = s.run("MATCH (c:Claim {id: $id}) RETURN c", id=claim_id)
            record = result.single()
            return dict(record["c"]) if record else None

    def get_claims_by_topic(self, topic_name: str, limit: int = 20) -> list[dict[str, Any]]:
        """Return active claims belonging to a topic."""
        with self._session() as s:
            result = s.run(
                """
                MATCH (c:Claim)-[:BELONGS_TO]->(t:Topic {name: $name})
                WHERE c.status = 'active'
                RETURN c ORDER BY c.confidence DESC LIMIT $limit
                """,
                name=topic_name.lower(),
                limit=limit,
            )
            return [dict(r["c"]) for r in result]

    def search_claims(self, keyword: str, limit: int = 20) -> list[dict[str, Any]]:
        """Keyword search across claim texts (case-insensitive contains)."""
        with self._session() as s:
            result = s.run(
                """
                MATCH (c:Claim)
                WHERE toLower(c.text) CONTAINS toLower($keyword)
                  AND c.status <> 'retracted'
                RETURN c ORDER BY c.confidence DESC LIMIT $limit
                """,
                keyword=keyword,
                limit=limit,
            )
            return [dict(r["c"]) for r in result]

    def find_related_claims(self, claim_id: str, limit: int = 10) -> list[dict[str, Any]]:
        """Find claims sharing topics or entities with the given claim."""
        with self._session() as s:
            result = s.run(
                """
                MATCH (c:Claim {id: $id})-[:BELONGS_TO|MENTIONS]->(shared)
                      <-[:BELONGS_TO|MENTIONS]-(other:Claim)
                WHERE other.id <> $id AND other.status = 'active'
                RETURN DISTINCT other, count(shared) AS overlap
                ORDER BY overlap DESC LIMIT $limit
                """,
                id=claim_id,
                limit=limit,
            )
            return [dict(r["other"]) for r in result]

    def update_claim_confidence(self, claim_id: str, new_confidence: float) -> None:
        """Update the confidence score of an existing claim."""
        with self._session() as s:
            s.run(
                "MATCH (c:Claim {id: $id}) SET c.confidence = $confidence",
                id=claim_id,
                confidence=new_confidence,
            )

    def update_claim_status(self, claim_id: str, status: str) -> None:
        """Change the status field of a claim."""
        with self._session() as s:
            s.run(
                "MATCH (c:Claim {id: $id}) SET c.status = $status",
                id=claim_id,
                status=status,
            )

    # ------------------------------------------------------------------
    # Topic operations
    # ------------------------------------------------------------------

    def upsert_topic(self, topic: Topic) -> str:
        """Merge a Topic node; return its name."""
        with self._session() as s:
            s.run(
                """
                MERGE (t:Topic {name: $name})
                SET t.description = $description
                """,
                name=topic.name.lower(),
                description=topic.description or "",
            )
        return topic.name.lower()

    def link_claim_to_topic(self, claim_id: str, topic_name: str) -> None:
        with self._session() as s:
            s.run(
                """
                MATCH (c:Claim {id: $claim_id})
                MATCH (t:Topic {name: $topic_name})
                MERGE (c)-[:BELONGS_TO]->(t)
                """,
                claim_id=claim_id,
                topic_name=topic_name.lower(),
            )

    # ------------------------------------------------------------------
    # Entity operations
    # ------------------------------------------------------------------

    def upsert_entity(self, entity: Entity) -> str:
        """Merge an Entity node; return its name."""
        with self._session() as s:
            s.run(
                """
                MERGE (e:Entity {name: $name})
                SET e.entity_type = $entity_type
                """,
                name=entity.name.lower(),
                entity_type=entity.entity_type.value,
            )
        return entity.name.lower()

    def link_claim_to_entity(self, claim_id: str, entity_name: str) -> None:
        with self._session() as s:
            s.run(
                """
                MATCH (c:Claim {id: $claim_id})
                MATCH (e:Entity {name: $entity_name})
                MERGE (c)-[:MENTIONS]->(e)
                """,
                claim_id=claim_id,
                entity_name=entity_name.lower(),
            )

    # ------------------------------------------------------------------
    # Relationship operations
    # ------------------------------------------------------------------

    def create_claim_relationship(self, rel: ClaimRelationship) -> None:
        """Create a directed edge between two claims."""
        with self._session() as s:
            s.run(
                f"""
                MATCH (a:Claim {{id: $from_id}})
                MATCH (b:Claim {{id: $to_id}})
                MERGE (a)-[r:{rel.relationship_type.value}]->(b)
                SET r.strength     = $strength,
                    r.explanation  = $explanation,
                    r.debate_id    = $debate_id
                """,
                from_id=rel.from_claim_id,
                to_id=rel.to_claim_id,
                strength=rel.strength,
                explanation=rel.explanation,
                debate_id=rel.debate_id or "",
            )

    # ------------------------------------------------------------------
    # Graph export (for visualisation)
    # ------------------------------------------------------------------

    def get_graph_data(
        self,
        limit_claims: int = 100,
        include_disputed: bool = True,
    ) -> dict[str, Any]:
        """
        Return the graph as {nodes: [...], edges: [...]} for the 3D frontend.
        """
        status_filter = (
            "WHERE c.status IN ['active','disputed']"
            if include_disputed
            else "WHERE c.status = 'active'"
        )

        with self._session() as s:
            # Claims
            claim_result = s.run(
                f"""
                MATCH (c:Claim) {status_filter}
                RETURN c ORDER BY c.confidence DESC LIMIT $limit
                """,
                limit=limit_claims,
            )
            claim_ids = set()
            nodes = []
            for r in claim_result:
                c = dict(r["c"])
                claim_ids.add(c["id"])
                nodes.append({
                    "id": c["id"],
                    "label": c["text"][:80],
                    "type": "claim",
                    "confidence": c.get("confidence", 0.5),
                    "status": c.get("status", "active"),
                    "claim_type": c.get("claim_type", "factual"),
                })

            # Topics linked to those claims
            topic_result = s.run(
                """
                MATCH (c:Claim)-[:BELONGS_TO]->(t:Topic)
                WHERE c.id IN $ids
                RETURN DISTINCT t
                """,
                ids=list(claim_ids),
            )
            topic_names: set[str] = set()
            for r in topic_result:
                t = dict(r["t"])
                if t["name"] not in topic_names:
                    topic_names.add(t["name"])
                    nodes.append({
                        "id": f"topic_{t['name']}",
                        "label": t["name"],
                        "type": "topic",
                    })

            # Entities
            entity_result = s.run(
                """
                MATCH (c:Claim)-[:MENTIONS]->(e:Entity)
                WHERE c.id IN $ids
                RETURN DISTINCT e
                """,
                ids=list(claim_ids),
            )
            entity_names: set[str] = set()
            for r in entity_result:
                e = dict(r["e"])
                if e["name"] not in entity_names:
                    entity_names.add(e["name"])
                    nodes.append({
                        "id": f"entity_{e['name']}",
                        "label": e["name"],
                        "type": "entity",
                        "entity_type": e.get("entity_type", "concept"),
                    })

            # All relationships between these nodes
            rel_result = s.run(
                """
                MATCH (a:Claim)-[r]->(b)
                WHERE a.id IN $ids
                RETURN a.id AS from,
                       CASE
                         WHEN b:Topic   THEN b.name
                         WHEN b:Entity  THEN b.name
                         ELSE b.id
                       END AS to,
                       type(r) AS rel_type,
                       r.strength AS strength,
                       r.explanation AS explanation
                """,
                ids=list(claim_ids),
            )
            edges = []
            for r in rel_result:
                to_id = r["to"]
                rel_type = r["rel_type"]
                # Map topic/entity targets to their prefixed ids used in nodes
                if rel_type == "BELONGS_TO":
                    to_id = f"topic_{to_id}"
                elif rel_type == "MENTIONS":
                    to_id = f"entity_{to_id}"
                edges.append({
                    "from": r["from"],
                    "to": to_id,
                    "type": rel_type,
                    "strength": r["strength"] or 0.5,
                    "explanation": r["explanation"] or "",
                })

        return {"nodes": nodes, "edges": edges}

    # ------------------------------------------------------------------
    # Health metrics
    # ------------------------------------------------------------------

    def get_health_report(self) -> GraphHealthReport:
        """Compute graph health statistics."""
        with self._session() as s:
            stats = s.run(
                """
                MATCH (c:Claim)
                WITH count(c) AS total,
                     sum(CASE WHEN c.status = 'active' THEN 1 ELSE 0 END) AS active,
                     sum(CASE WHEN c.status = 'disputed' THEN 1 ELSE 0 END) AS disputed,
                     avg(c.confidence) AS avg_conf
                RETURN total, active, disputed, avg_conf
                """
            ).single()

            sources = s.run("MATCH (s:Source) RETURN count(s) AS n").single()["n"]
            topics = s.run("MATCH (t:Topic) RETURN count(t) AS n").single()["n"]
            entities = s.run("MATCH (e:Entity) RETURN count(e) AS n").single()["n"]
            rels = s.run("MATCH ()-[r]->() RETURN count(r) AS n").single()["n"]

            # Orphans: claims with no relationships at all
            orphans = s.run(
                """
                MATCH (c:Claim)
                WHERE NOT (c)-[]-()
                RETURN count(c) AS n
                """
            ).single()["n"]

        total = stats["total"] or 0
        avg_conf = float(stats["avg_conf"] or 0.0)

        # Simple health formula:
        # penalise for orphans and disputed claims, reward for high confidence
        orphan_ratio = orphans / max(total, 1)
        disputed_ratio = (stats["disputed"] or 0) / max(total, 1)
        health = max(0.0, avg_conf - (orphan_ratio * 0.3) - (disputed_ratio * 0.2))

        return GraphHealthReport(
            total_claims=total,
            active_claims=stats["active"] or 0,
            disputed_claims=stats["disputed"] or 0,
            total_sources=sources,
            total_topics=topics,
            total_entities=entities,
            total_relationships=rels,
            avg_confidence=round(avg_conf, 3),
            orphan_claims=orphans,
            duplicate_clusters=0,  # computed by Gardener
            health_score=round(health, 3),
        )


# ======================================================================
# Singleton accessor
# ======================================================================

_graph_client: Optional[GraphClient] = None


def get_graph_client() -> GraphClient:
    """Return the singleton GraphClient. Creates it on first call."""
    global _graph_client
    if _graph_client is None:
        _graph_client = GraphClient()
        _graph_client.ensure_schema()
    return _graph_client


def reset_graph_client() -> None:
    """Force re-read of active workspace on next get_graph_client() call."""
    global _graph_client
    _graph_client = None
