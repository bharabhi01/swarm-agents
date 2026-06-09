from __future__ import annotations

from swarm.config import Settings
from swarm.llm import LLMClient
from swarm.models import PainPoint, RankedIdea, ScoringWeights, SubScores
from swarm.observability import ObservabilityStore


SCORING_SYSTEM = """You are a SaaS opportunity scorer. Score each pain point on four dimensions (0.0 to 1.0):
- demand: signal strength from frequency, urgency, engagement
- mrr_potential: B2B willingness-to-pay, existing paid alternatives
- build_speed: 1.0 = trivial CRUD tool, 0.0 = complex ML/real-time
- low_competition: 1.0 = whitespace, 0.0 = crowded market

Also provide confidence (0-1) and a one-sentence rationale.

Return ONLY JSON array with objects:
{ "id": "<pain_point_id>", "demand": 0.0, "mrr_potential": 0.0, "build_speed": 0.0, "low_competition": 0.0, "confidence": 0.0, "rationale": "..." }"""


class ScoringAgent:
    name = "scoring"

    def __init__(self, settings: Settings, store: ObservabilityStore) -> None:
        self.settings = settings
        self.llm = LLMClient(settings, store)
        self.weights = settings.scoring_weights.normalized()

    def rank(self, pain_points: list[PainPoint], run_id: str) -> list[RankedIdea]:
        if not pain_points:
            return []

        if self.settings.use_demo_mode() or not self.llm.available:
            return self._demo_rank(pain_points)

        payload = [p.model_dump() for p in pain_points]
        result = self.llm.complete_json(
            run_id=run_id,
            agent_name=self.name,
            system=SCORING_SYSTEM,
            user=f"Score these pain points:\n{payload}",
            model=self.settings.gemini_model,
        )
        scores_by_id = {item["id"]: item for item in result}
        ranked: list[RankedIdea] = []
        for pp in pain_points:
            scores = scores_by_id.get(pp.id, {})
            sub = SubScores(
                demand=float(scores.get("demand", 0.5)),
                mrr_potential=float(scores.get("mrr_potential", 0.5)),
                build_speed=float(scores.get("build_speed", 0.5)),
                low_competition=float(scores.get("low_competition", 0.5)),
            )
            composite = self._composite(sub)
            ranked.append(
                RankedIdea(
                    pain_point=pp,
                    composite_score=composite,
                    sub_scores=sub,
                    confidence=float(scores.get("confidence", 0.6)),
                    rationale=scores.get("rationale", ""),
                )
            )
        ranked.sort(key=lambda r: r.composite_score, reverse=True)
        return ranked

    def _composite(self, sub: SubScores) -> float:
        w = self.weights
        return (
            sub.demand * w.demand
            + sub.mrr_potential * w.mrr_potential
            + sub.build_speed * w.build_speed
            + sub.low_competition * w.low_competition
        )

    def _demo_rank(self, pain_points: list[PainPoint]) -> list[RankedIdea]:
        ranked: list[RankedIdea] = []
        for idx, pp in enumerate(pain_points):
            base = 0.85 - idx * 0.06
            sub = SubScores(
                demand=min(1.0, pp.urgency + 0.1),
                mrr_potential=base,
                build_speed=0.7 + (idx % 3) * 0.05,
                low_competition=0.55 + (idx % 2) * 0.15,
            )
            ranked.append(
                RankedIdea(
                    pain_point=pp,
                    composite_score=self._composite(sub),
                    sub_scores=sub,
                    confidence=0.65 + (0.05 * (len(pain_points) - idx)),
                    rationale=f"Demo score for '{pp.title}' based on urgency and category fit.",
                )
            )
        ranked.sort(key=lambda r: r.composite_score, reverse=True)
        return ranked
