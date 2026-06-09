# Swarm Agents

Autonomous SaaS discovery and shipping system — a 6-layer agent pipeline that discovers validated pain points, scores opportunities, and (in future phases) builds, deploys, and closes the feedback loop.

## Phase 1 (current)

Layers 1–2 are implemented:

| Layer | Status | Description |
|-------|--------|-------------|
| 1 — Research & Discovery | ✅ | Hacker News + Product Hunt scrapers + synthesis agent |
| 2 — Scoring & Ranking | ✅ | Weighted rubric + human gate for idea approval |
| 3 — Spec & Architecture | 🔜 | Stubbed for Phase 2 |
| 4 — Build & Review | 🔜 | Cursor SDK integration planned |
| 5 — Deploy & Distribute | 🔜 | Railway/Vercel + marketing agents |
| 6 — Feedback Loop | 🔜 | Mention monitoring + weekly digest |

## Quick start

```bash
# Install
python -m venv .venv
source .venv/bin/activate
pip install -e .

# Copy env and run in demo mode (no API keys needed)
cp .env.example .env
swarm status
swarm run --auto-approve
```

Output is written to `data/runs/<run_id>/pipeline_result.json`.

## Commands

```bash
swarm status          # Check API key configuration
swarm research        # Layer 1 only (scrape + synthesize)
swarm score <file>    # Layer 2 only on existing pain points
swarm run             # Full pipeline with interactive human gate
swarm run --auto-approve  # Full pipeline, auto-approve top 3
```

## Configuration

Scoring weights (from PRD) are configurable in code via `ScoringWeights`:

- Demand signal: 30%
- MRR potential: 30%
- Build speed: 25%
- Low competition: 15%

**Data sources:**
- **Hacker News** — live via Algolia API, no key needed
- **Product Hunt** — requires `PRODUCTHUNT_CLIENT_ID` + `PRODUCTHUNT_CLIENT_SECRET` from [api.producthunt.com](https://api.producthunt.com/v2/oauth/applications)

Set `GEMINI_API_KEY` for live LLM synthesis/scoring via **Gemini 3.5 Flash**. Without it, `SWARM_DEMO_MODE=1` uses curated sample data.

## Architecture

```
CLI → LangGraph Orchestrator → Layer 1 Agents → Synthesis → Scoring → Human Gate → Persist
                                      ↓
                              Memory Bus (in-memory / Redis)
                                      ↓
                              SQLite observability
```

Each layer exposes JSON input/output contracts. See `docs/superpowers/specs/2026-06-09-swarm-agents-phase1-design.md` for the full design.

## Project structure

```
swarm/
  agents/       # Hacker News, Product Hunt, Synthesis, Scoring
  gates/        # Human-in-the-loop approval
  orchestrator/ # LangGraph pipeline
  cli.py        # Typer CLI entry point
  config.py     # Settings from .env
  models.py     # Pydantic contracts
  memory.py     # Shared state bus
  observability.py  # SQLite cost audit log
  llm.py        # Google Gemini client
```

## Next steps (Phase 2)

1. Layer 3: Spec + Architect + Validator agents
2. Layer 4: Cursor SDK code agent for autonomous builds
3. GitHub Actions CI/CD + Layer 5 deploy/marketing
4. Layer 6 feedback monitoring loop
