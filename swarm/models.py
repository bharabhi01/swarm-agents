from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class Source(str, Enum):
    HACKERNEWS = "hackernews"
    PRODUCTHUNT = "producthunt"
    SYNTHESIS = "synthesis"


class PainPoint(BaseModel):
    id: str
    title: str
    source: Source
    frequency: int = Field(ge=1, description="Number of raw signals clustered")
    urgency: float = Field(ge=0.0, le=1.0)
    category: str
    raw_quotes: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SubScores(BaseModel):
    demand: float = Field(ge=0.0, le=1.0)
    mrr_potential: float = Field(ge=0.0, le=1.0)
    build_speed: float = Field(ge=0.0, le=1.0, description="Higher = faster to build")
    low_competition: float = Field(ge=0.0, le=1.0)


class RankedIdea(BaseModel):
    pain_point: PainPoint
    composite_score: float = Field(ge=0.0, le=1.0)
    sub_scores: SubScores
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = ""


class ScoringWeights(BaseModel):
    demand: float = 0.30
    mrr_potential: float = 0.30
    build_speed: float = 0.25
    low_competition: float = 0.15

    def normalized(self) -> ScoringWeights:
        total = self.demand + self.mrr_potential + self.build_speed + self.low_competition
        if total == 0:
            return ScoringWeights()
        return ScoringWeights(
            demand=self.demand / total,
            mrr_potential=self.mrr_potential / total,
            build_speed=self.build_speed / total,
            low_competition=self.low_competition / total,
        )


class ResearchConfig(BaseModel):
    hn_queries: List[str] = Field(
        default_factory=lambda: [
            "Ask HN: tool",
            "Ask HN: alternative",
            "who has built",
            "alternative to",
            "Show HN",
            "frustrated with",
        ]
    )
    producthunt_topics: List[str] = Field(
        default_factory=lambda: ["saas", "productivity", "developer-tools", "ai", "no-code"]
    )
    lookback_hours: int = 168


class RawSignal(BaseModel):
    text: str
    source: Source
    url: Optional[str] = None
    engagement: int = 0
    captured_at: datetime = Field(default_factory=datetime.utcnow)


class PipelineState(BaseModel):
    run_id: str
    pain_points: List[PainPoint] = Field(default_factory=list)
    ranked_ideas: List[RankedIdea] = Field(default_factory=list)
    approved_idea_ids: List[str] = Field(default_factory=list)
    gate_1_passed: bool = False
    errors: List[str] = Field(default_factory=list)
