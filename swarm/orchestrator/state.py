from __future__ import annotations

from typing import Annotated, TypedDict

from swarm.models import PainPoint, RankedIdea


def merge_errors(existing: list[str], new: list[str]) -> list[str]:
    return existing + new


class GraphState(TypedDict):
    run_id: str
    pain_points: list[PainPoint]
    ranked_ideas: list[RankedIdea]
    approved_idea_ids: list[str]
    gate_1_passed: bool
    errors: Annotated[list[str], merge_errors]
    auto_approve: bool
