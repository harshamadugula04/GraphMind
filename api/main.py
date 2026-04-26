"""
api/main.py
-----------
FastAPI application entry point.
Mounts all route groups and configures CORS for the frontend.
"""

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import debug, graph, ingest, query, health_routes
from config.settings import get_settings
from core.graph_client import get_graph_client
from core.llm_provider import get_provider

# ── Logging ───────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


# ── Lifespan: startup / shutdown ──────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup checks, then yield, then clean up."""
    settings = get_settings()
    logger.info("=" * 60)
    logger.info("SEKG — Self-Evolving Knowledge Graph Agent")
    logger.info("Domain: %s", settings.research_domain)
    logger.info("LLM: %s @ %s", settings.ollama_model, settings.ollama_base_url)
    logger.info("Neo4j: %s", settings.neo4j_uri)

    # Health checks
    try:
        graph = get_graph_client()
        neo4j_ok = graph.health_check()
        logger.info("Neo4j: %s", "✓ connected" if neo4j_ok else "UNREACHABLE")
    except Exception as exc:
        logger.error("Neo4j startup error: %s", exc)

    try:
        provider = get_provider()
        if hasattr(provider, "health_check"):
            ollama_ok = provider.health_check()
            logger.info("Ollama: %s", "✓ model ready" if ollama_ok else "model not found")
    except Exception as exc:
        logger.error("Ollama startup error: %s", exc)

    logger.info("API ready — http://%s:%d", settings.api_host, settings.api_port)
    logger.info("=" * 60)
    yield
    logger.info("SEKG shutting down")


# ── App factory ───────────────────────────────────────────────────────
def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="SEKG — Self-Evolving Knowledge Graph Agent",
        description="Multi-agent AI Safety research knowledge system",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS — allow the Vite/HTML frontend on any port
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount routes
    app.include_router(ingest.router, prefix="/api/ingest", tags=["Ingest"])
    app.include_router(query.router, prefix="/api/query", tags=["Query"])
    app.include_router(graph.router, prefix="/api/graph", tags=["Graph"])
    app.include_router(health_routes.router, prefix="/api/health", tags=["Health"])
    app.include_router(debug.router, prefix="/api/debug", tags=["Debug"])

    @app.get("/", tags=["Root"])
    async def root():
        return {
            "name": "SEKG API",
            "status": "running",
            "domain": settings.research_domain,
            "docs": "/docs",
        }

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    s = get_settings()
    uvicorn.run("api.main:app", host=s.api_host, port=s.api_port, reload=s.api_debug)
