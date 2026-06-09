# Swarm Agents — Phase 1 Design

## Scope

Phase 1 delivers the Week 1–2 milestone from the PRD: **Research pipeline live** (Layers 1 + 2) with orchestration foundation for Layers 3–6.

Out of scope for Phase 1: build agents, deploy, marketing, feedback loop.

## Architecture

```
CLI (swarm run research|score|pipeline)
        │
        ▼
LangGraph Orchestrator
        │
   ┌────┴────┐
   ▼         ▼
Layer 1    Layer 2
Research   Scoring
   │         │
   └────┬────┘
        ▼
  Memory Bus (in-memory default, Redis optional)
        │
        ▼
  SQLite observability (tokens, latency, output hash)
```

Each layer exposes a JSON input/output contract. Agents are independent modules that can run standalone or via the graph.

## Tech choices

| Concern | Choice | Rationale |
|---------|--------|-----------|
| Language | Python 3.11+ | PRAW, ecosystem fit per PRD |
| Orchestration | LangGraph | Stateful pipelines, human-in-the-loop gates |
| LLM | Google Gemini 3.5 Flash | Fast, cost-efficient agentic reasoning |
| State | In-memory dict + optional Redis | PRD allows in-memory for dev |
| Observability | SQLite | Per NFR cost audit |
| External APIs | Real when keys present, mock/demo otherwise | Runnable without all API keys |

## Layer 1 — Research & Discovery

**Input:** `ResearchConfig` (subreddits, search terms, lookback hours)

**Output:** `list[PainPoint]` with fields:
- `id`, `title`, `source`, `frequency`, `urgency`, `category`, `raw_quotes[]`

**Agents:**
- Reddit (PRAW)
- X/Twitter (API v2)
- Trends (SerpAPI)
- Hacker News (Algolia API — no key required)
- Synthesis (Gemini 3.5 Flash — dedupe, cluster, tag)

## Layer 2 — Scoring & Ranking

**Input:** `list[PainPoint]`

**Output:** `list[RankedIdea]` with composite score, sub-scores, confidence

**Scoring weights (configurable):**
- Demand 30%, MRR 30%, Build speed 25%, Low competition 15%

**Human Gate 1:** CLI prompts user to approve top N ideas before proceeding to Layer 3 (stub in Phase 1).

## Human gates

Gates are checkpoint nodes in LangGraph. Phase 1 implements Gate 1 (idea approval). Gates 2–3 are stubbed with pass-through for future phases.

## Mock mode

When `SWARM_DEMO_MODE=1` or API keys are missing, scrapers return curated sample signals so the full pipeline is demonstrable offline.

## File layout

```
swarm/
  __init__.py
  cli.py
  config.py
  models.py
  memory.py
  observability.py
  llm.py
  agents/
    base.py
    reddit.py
    twitter.py
    trends.py
    hackernews.py
    synthesis.py
    scoring.py
  gates/
    human.py
  orchestrator/
    graph.py
    state.py
```

## Error handling

- Rate limiting: exponential backoff with jitter on all HTTP clients
- Agent failures: log + continue (partial results better than halt)
- LLM failures: retry once, then surface error to CLI

## Phase 2 preview (not built now)

- Layer 3: Spec + Architecture agents
- Layer 4: Cursor SDK code agent integration
- Layer 5–6: Deploy + feedback
