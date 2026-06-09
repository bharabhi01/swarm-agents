"""Layer 3 agents — Spec, Architecture, Validator (Phase 2 stub)."""

from __future__ import annotations

from swarm.models import PainPoint, RankedIdea


class SpecAgent:
    """Writes lean PRD from approved idea. Implemented in Phase 2."""

    name = "spec"

    def generate(self, idea: RankedIdea) -> str:
        pp = idea.pain_point
        return f"""# PRD: {pp.title}

## Problem
Users report: {pp.raw_quotes[0] if pp.raw_quotes else pp.title}

## User stories
- As a user, I want a minimal tool addressing this pain so I stop paying for bloated alternatives.

## Acceptance criteria
- [ ] Core workflow complete in <500 LOC
- [ ] Auth + billing stub
- [ ] Deployable to Railway/Vercel

## Non-goals
- Enterprise features
- Mobile apps

## Monetisation
Freemium, $9/mo pro tier
"""


class ArchitectAgent:
    name = "architect"

    def generate(self, spec_md: str, idea: RankedIdea) -> dict:
        return {
            "stack": {"backend": "Go", "frontend": "React", "db": "SQLite"},
            "file_tree": ["cmd/server/main.go", "web/src/App.tsx", "migrations/001_init.sql"],
            "api_contract": {"POST /api/v1/items": "create item", "GET /api/v1/items": "list items"},
        }


class ValidatorAgent:
    name = "validator"

    def validate(self, spec_md: str, architecture: dict) -> list[str]:
        issues = []
        if "auth" not in spec_md.lower():
            issues.append("Missing auth flow in spec")
        if "billing" not in spec_md.lower():
            issues.append("Missing billing flow in spec")
        return issues
