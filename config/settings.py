"""
config/settings.py
------------------
Centralised configuration for SEKG.
All values are read from environment variables (via .env file).
No hardcoded secrets or magic numbers anywhere else in the codebase.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ------------------------------------------------------------------
    # LLM Provider
    # ------------------------------------------------------------------
    llm_provider: str = "ollama"          # "ollama" | "mock"
    ollama_model: str = "llama3.1"        # default model
    ollama_base_url: str = "http://localhost:11434"
    ollama_timeout: int = 120             # seconds before giving up

    # ------------------------------------------------------------------
    # Neo4j
    # ------------------------------------------------------------------
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "neo4j"

    # ------------------------------------------------------------------
    # FastAPI
    # ------------------------------------------------------------------
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_debug: bool = True

    # ------------------------------------------------------------------
    # Agent temperatures  (low = deterministic, high = creative)
    # ------------------------------------------------------------------
    extraction_temperature: float = 0.1
    debate_temperature: float = 0.2
    navigator_temperature: float = 0.6
    gardener_temperature: float = 0.1

    # ------------------------------------------------------------------
    # Confidence & similarity thresholds
    # ------------------------------------------------------------------
    min_confidence_threshold: float = 0.2
    debate_trigger_threshold: float = 0.6
    merge_similarity_threshold: float = 0.85

    # ------------------------------------------------------------------
    # Graph health
    # ------------------------------------------------------------------
    max_orphan_age_days: int = 30
    health_check_interval_hours: int = 24

    # ------------------------------------------------------------------
    # Domain
    # ------------------------------------------------------------------
    research_domain: str = "AI Safety and Alignment"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings singleton.  Import and call this everywhere."""
    return Settings()
