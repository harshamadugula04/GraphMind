# GraphMind — Self-Evolving Knowledge Graph Agent

> A multi-agent AI system that ingests research text, extracts structured knowledge claims into a Neo4j graph database, automatically debates contradictions, and answers questions with cited evidence — running entirely free on local hardware.

![GraphMind 3D Graph](https://img.shields.io/badge/Three.js-3D%20Graph-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green) ![Neo4j](https://img.shields.io/badge/Neo4j-Graph%20DB-orange) ![Ollama](https://img.shields.io/badge/Ollama-Local%20LLM-purple) ![Cost](https://img.shields.io/badge/Cost-%240-brightgreen)

---

## What It Does

GraphMind turns unstructured research text into a living, queryable knowledge graph. Paste any research article, paper, or text — the system automatically:

- **Extracts** every factual claim with confidence scores
- **Debates** contradicting claims and marks disputed knowledge
- **Answers** your questions with cited evidence from the graph
- **Synthesises** high-level insights across your entire knowledge base
- **Manages** multiple isolated workspaces for different research domains

---

## Demo

| Feature | Description |
|---------|-------------|
| 🌐 3D Graph | Force-directed graph with physics simulation, hover tooltips, click to explore |
| 📥 Ingest | Paste any text → claims extracted in ~30 seconds |
| 🔍 Ask | Natural language Q&A with citation trails |
| 📊 Health | Graph quality metrics and automated maintenance |
| 💡 Insights | AI-generated field intelligence reports |
| 🗂 Workspaces | Multiple isolated Neo4j databases per research domain |

---

## Architecture

```
GraphMind/
├── agents/                      # Six specialised AI agents
│   ├── claim_extractor.py       # Extracts structured claims from raw text
│   ├── debate_agent.py          # Debates conflicting claims, updates confidence
│   ├── graph_gardener.py        # Merges duplicates, prunes orphan nodes
│   ├── research_navigator.py    # Answers questions with citation trails
│   ├── source_credibility_agent.py  # Scores source trustworthiness
│   └── insight_synthesizer.py   # Generates high-level field intelligence
│
├── api/                         # FastAPI backend
│   ├── main.py                  # App entry point with lifespan management
│   └── routes/
│       ├── ingest.py            # POST /api/ingest/
│       ├── query.py             # POST /api/query/, GET /api/query/insights
│       ├── graph.py             # GET /api/graph/, /api/graph/search
│       ├── health_routes.py     # GET /api/health/, POST /api/health/maintain
│       └── debug.py             # Workspace management endpoints
│
├── core/                        # Shared infrastructure
│   ├── llm_provider.py          # LLM abstraction (Ollama/Mock — swap with one env var)
│   ├── graph_client.py          # All Neo4j operations, workspace-aware sessions
│   └── models.py                # Pydantic data models
│
├── config/
│   └── settings.py              # All config loaded from .env
│
├── graphmind-ui/                # React frontend
│   └── src/
│       ├── components/
│       │   ├── Graph3D.jsx      # Three.js 3D force-directed graph
│       │   ├── Header.jsx       # Navigation and stats bar
│       │   ├── WorkspaceSwitcher.jsx  # Multi-workspace management
│       │   ├── NodePanel.jsx    # Node detail panel
│       │   ├── AnswerPanel.jsx  # Research navigator results
│       │   └── InsightsPanel.jsx     # Insight synthesis display
│       ├── pages/               # Tab page components
│       └── api/client.js        # API client
│
├── scripts/
│   └── seed_graph.py            # Seeds graph with demo data
│
├── start.py                     # Single command launcher
├── requirements.txt
└── .env.example
```

---

## Six AI Agents

| Agent | Responsibility |
|-------|---------------|
| **Claim Extractor** | Parses raw text → structured JSON claims with confidence scores |
| **Debate Agent** | Finds contradicting claims, argues both sides, updates confidence |
| **Graph Gardener** | Merges duplicates, prunes orphans, computes health metrics |
| **Research Navigator** | Keyword retrieval → LLM reasoning → cited answer |
| **Source Credibility Agent** | Scores source trustworthiness before ingestion |
| **Insight Synthesizer** | Surveys entire graph → tensions, consensus, open questions |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| AI Model | Llama 3.2 via Ollama (local, free, no API key) |
| Graph Database | Neo4j Desktop (multi-database workspace support) |
| Backend | FastAPI + Uvicorn (Python 3.11) |
| Frontend | React 18 + Vite |
| 3D Visualisation | Three.js (force-directed graph with physics) |
| Data Validation | Pydantic v2 |
| HTTP Client | HTTPX (backend), Axios (frontend) |

**Total running cost: $0**

---

## Quick Start

### Prerequisites
- Python 3.11+
- [Ollama](https://ollama.ai) installed
- [Neo4j Desktop](https://neo4j.com/download/) installed
- Node.js 18+

### 1. Pull the AI model
```bash
ollama pull llama3.2
```

### 2. Create a Neo4j database
Open Neo4j Desktop → Create instance → Start it

### 3. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env — set NEO4J_PASSWORD to your Neo4j password
```

### 5. Set up the React frontend
```bash
cd graphmind-ui
npm install
npm install three @react-three/fiber @react-three/drei axios react-router-dom
cd ..
```

### 6. Seed demo data (optional)
```bash
python scripts/seed_graph.py
```

### 7. Launch everything
```bash
python start.py
```

Opens automatically at `http://localhost:5173`

---

## Key Design Decisions

**LLM Provider Abstraction** — `core/llm_provider.py` defines a base class that every agent calls. Swapping from Ollama to OpenAI or Claude requires changing one environment variable. No agent ever imports `ollama` directly.

**No Framework Wrappers** — Agent logic is built directly without LangChain or LlamaIndex, demonstrating understanding of underlying patterns rather than configuration of existing abstractions.

**Multi-Workspace Architecture** — Each workspace is a separate Neo4j database, created and managed via the API. State persists in `workspaces.json` across server restarts.

**Background Debates** — The debate agent runs asynchronously after ingestion returns, so the UI never blocks waiting for debate completion.

---

## Graph Schema

**Node Types:** `Claim` · `Source` · `Topic` · `Entity`

**Edge Types:** `SUPPORTS` · `CONTRADICTS` · `REFINES` · `PREREQUISITE_OF` · `REVISED_BY` · `MENTIONS` · `BELONGS_TO`

---

## Author

Built by **Harsha Madugula**
- GitHub: [@harshamadugula04](https://github.com/harshamadugula04)
