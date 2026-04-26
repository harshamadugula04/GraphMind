"""api/routes/debug.py — System diagnostics + workspace management (persistent)."""
import json
import logging
import re
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from core.graph_client import get_graph_client
from core.llm_provider import get_provider
from config.settings import get_settings

router = APIRouter()
logger = logging.getLogger(__name__)

# ── Persistence file — survives server restarts ───────────────────
WORKSPACES_FILE = Path(__file__).parent.parent.parent / "workspaces.json"

def _load_state() -> dict:
    """Load workspace state from disk."""
    if WORKSPACES_FILE.exists():
        try:
            return json.loads(WORKSPACES_FILE.read_text())
        except Exception:
            pass
    return {
        "active": "neo4j",
        "workspaces": {
            "neo4j": {
                "db_name": "neo4j",
                "name": "AI Safety and Alignment",
                "domain": get_settings().research_domain,
            }
        }
    }

def _save_state() -> None:
    """Persist workspace state to disk."""
    try:
        WORKSPACES_FILE.write_text(json.dumps(_state, indent=2))
    except Exception as exc:
        logger.warning("Could not save workspace state: %s", exc)

# Load state on module import
_state = _load_state()


def get_active_workspace() -> dict:
    active_db = _state.get("active", "neo4j")
    return _state["workspaces"].get(active_db, {
        "db_name": "neo4j",
        "name": "AI Safety and Alignment",
        "domain": get_settings().research_domain,
    })

def get_active_domain() -> str:
    return get_active_workspace().get("domain", get_settings().research_domain)

def get_active_db() -> str:
    return _state.get("active", "neo4j")


# ── Models ─────────────────────────────────────────────────────────
class WorkspaceCreate(BaseModel):
    name: str
    domain: str

class WorkspaceSwitch(BaseModel):
    db_name: str


def _slugify(name: str) -> str:
    slug = re.sub(r'[^a-z0-9]', '', name.lower().replace(' ', ''))
    return slug[:30] or "workspace"


# ── System status ──────────────────────────────────────────────────
@router.get("/status")
async def system_status() -> dict:
    s = get_settings()
    provider = get_provider()

    neo4j_ok = False
    try:
        neo4j_ok = get_graph_client().health_check()
    except Exception:
        pass

    ollama_ok = False
    try:
        if hasattr(provider, "health_check"):
            ollama_ok = provider.health_check()
        else:
            ollama_ok = True
    except Exception:
        pass

    return {
        "neo4j":  {"connected": neo4j_ok, "uri": s.neo4j_uri},
        "ollama": {"connected": ollama_ok, "model": s.ollama_model, "url": s.ollama_base_url},
        "settings": {
            "domain":           get_active_domain(),
            "active_workspace": get_active_workspace(),
            "llm_provider":     s.llm_provider,
        },
    }

@router.get("/domain")
async def get_domain() -> dict:
    return {"domain": get_active_domain()}


# ── Workspace endpoints ────────────────────────────────────────────
@router.get("/workspaces")
async def list_workspaces() -> dict:
    return {
        "workspaces": list(_state["workspaces"].values()),
        "active": _state["active"],
    }


@router.post("/workspaces")
async def create_workspace(body: WorkspaceCreate) -> dict:
    name   = body.name.strip()
    domain = body.domain.strip()
    if not name or not domain:
        raise HTTPException(status_code=400, detail="Name and domain are required")

    db_name = _slugify(name)
    base, i = db_name, 1
    while db_name in _state["workspaces"]:
        db_name = f"{base}{i}"; i += 1

    # Create Neo4j database
    try:
        graph = get_graph_client()
        with graph._driver.session(database="system") as s:
            s.run(f"CREATE DATABASE `{db_name}` IF NOT EXISTS")
        logger.info("Created Neo4j database: %s", db_name)
    except Exception as exc:
        logger.error("Failed to create database %s: %s", db_name, exc)
        raise HTTPException(status_code=500, detail=f"Could not create database: {exc}")

    # Register and activate
    ws = {"db_name": db_name, "name": name, "domain": domain}
    _state["workspaces"][db_name] = ws
    _state["active"] = db_name
    _save_state()

    # Reset graph client so next query uses new database
    from core.graph_client import reset_graph_client
    reset_graph_client()

    # Setup schema on new database
    try:
        get_graph_client().ensure_schema()
    except Exception as exc:
        logger.warning("Schema setup failed: %s", exc)

    logger.info("Workspace created and activated: %s (%s)", name, db_name)
    return {"success": True, "workspace": ws, "message": f"Workspace '{name}' created and activated."}


@router.post("/workspaces/switch")
async def switch_workspace(body: WorkspaceSwitch) -> dict:
    db_name = body.db_name
    if db_name not in _state["workspaces"]:
        raise HTTPException(status_code=404, detail=f"Workspace '{db_name}' not found")

    _state["active"] = db_name
    _save_state()

    from core.graph_client import reset_graph_client
    reset_graph_client()

    ws = get_active_workspace()
    logger.info("Switched to workspace: %s", db_name)
    return {"success": True, "workspace": ws, "message": f"Switched to '{ws['name']}'."}


@router.delete("/workspaces/{db_name}")
async def delete_workspace(db_name: str) -> dict:
    if db_name == "neo4j":
        raise HTTPException(status_code=400, detail="Cannot delete the default workspace")
    if db_name not in _state["workspaces"]:
        raise HTTPException(status_code=404, detail="Workspace not found")

    try:
        graph = get_graph_client()
        with graph._driver.session(database="system") as s:
            s.run(f"DROP DATABASE `{db_name}` IF EXISTS")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not delete database: {exc}")

    ws_name = _state["workspaces"][db_name]["name"]
    del _state["workspaces"][db_name]

    if _state["active"] == db_name:
        _state["active"] = "neo4j"

    _save_state()

    from core.graph_client import reset_graph_client
    reset_graph_client()

    return {"success": True, "message": f"Workspace '{ws_name}' deleted.", "active": _state["active"]}
