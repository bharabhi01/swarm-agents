# Phase 1 Research Pipeline — Implementation Plan

> **Status:** ✅ Complete

**Goal:** Deliver Layer 1 (Research) + Layer 2 (Scoring) with LangGraph orchestration, human gate, and observability.

**Architecture:** Python CLI → LangGraph state machine → scraper agents → synthesis → scoring → human gate → JSON persistence.

**Tech Stack:** Python 3.9+, LangGraph, Google Gemini 3.5 Flash, PRAW, httpx, Pydantic, Typer, Rich, SQLite

---

## Completed tasks

- [x] Project scaffold (`pyproject.toml`, `swarm/` package)
- [x] Pydantic contracts (`PainPoint`, `RankedIdea`, `PipelineState`)
- [x] Settings + demo mode fallback
- [x] Memory bus (in-memory + optional Redis)
- [x] SQLite observability store
- [x] LLM client (Google Gemini 3.5 Flash)
- [x] Layer 1 agents: Reddit, Twitter, HN, Trends
- [x] Synthesis agent
- [x] Scoring agent with configurable weights
- [x] Human Gate 1 (interactive + auto-approve)
- [x] LangGraph orchestrator
- [x] CLI: `swarm run`, `research`, `score`, `status`
- [x] Layer 3 stubs for Phase 2

## Verification

```bash
pip install -e .
swarm run --auto-approve
# → data/runs/<run_id>/pipeline_result.json
```

## Phase 2 plan (next)

1. Layer 3: Wire Spec/Architect/Validator agents with Claude + human gate 2
2. Layer 4: Cursor SDK code agent integration
3. Layer 5: GitHub Actions + Railway/Vercel deploy agents
4. Layer 6: Feedback monitoring loop
