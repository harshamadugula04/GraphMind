# SEKG — Self-Evolving Knowledge Graph Agent

> A multi-agent AI Safety research tool that extracts claims into a Neo4j knowledge graph,
> debates contradictions, maintains graph health, and answers questions with citation trails.
> Runs **100% free** on your local machine using Ollama + Neo4j Desktop.

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.11+
- [Ollama](https://ollama.ai) running locally
- [Neo4j Desktop](https://neo4j.com/download/) with a database running

### 2. Pull the AI model
```bash
ollama pull llama3.1
```

### 3. Install dependencies
```bash
cd sekg
pip install -r requirements.txt
```

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env and set NEO4J_PASSWORD to your Neo4j password
```

### 5. Seed the graph with AI Safety data
```bash
python scripts/seed_graph.py
```

### 6. Start the backend
```bash
uvicorn api.main:app --reload
# API running at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### 7. Open the frontend
Open `ui/index.html` in your browser.

---

## 🤖 The Six Agents

| Agent | Role |
|-------|------|
| **Claim Extractor** | Extracts structured claims from raw text |
| **Debate Agent** | Debates conflicting claims, updates confidence |
| **Graph Gardener** | Merges duplicates, prunes low-confidence orphans |
| **Research Navigator** | Answers questions with cited evidence |
| **Source Credibility Agent** | Scores source trustworthiness before ingestion |
| **Insight Synthesizer** | Generates high-level field intelligence |

---

## 🏗️ Architecture

```
ui/index.html          ← 3D interactive frontend (Three.js)
api/main.py            ← FastAPI backend
agents/                ← Six specialised AI agents
core/
  llm_provider.py      ← LLM abstraction (Ollama/Mock)
  graph_client.py      ← All Neo4j operations
  models.py            ← Pydantic data models
config/settings.py     ← All config from .env
```

---

## 💰 Cost: $0
Everything runs locally. No API keys. No cloud services. No rate limits.
