from __future__ import annotations

import hashlib
import uuid

from swarm.config import Settings
from swarm.llm import LLMClient
from swarm.models import PainPoint, RawSignal, Source
from swarm.observability import ObservabilityStore


SYNTHESIS_SYSTEM = """You are a SaaS market research analyst. Given raw pain-point signals from social platforms,
deduplicate and cluster them into distinct pain points. Return ONLY valid JSON array.

Each item must have:
- title: concise pain point (max 80 chars)
- category: one of [productivity, finance, crm, scheduling, devtools, marketing, other]
- urgency: float 0-1
- raw_quotes: array of 1-3 representative quotes from the input
- source_tags: array of sources represented (hackernews, producthunt)

Cluster similar signals. Merge duplicates. Aim for 3-8 distinct pain points."""


class SynthesisAgent:
    name = "synthesis"

    def __init__(self, settings: Settings, store: ObservabilityStore) -> None:
        self.settings = settings
        self.llm = LLMClient(settings, store)

    def synthesize(self, signals: list[RawSignal], run_id: str) -> list[PainPoint]:
        if not signals:
            return []

        if self.settings.use_demo_mode() or not self.llm.available:
            return self._demo_synthesize(signals)

        payload = [
            {
                "text": s.text,
                "source": s.source.value,
                "engagement": s.engagement,
                "url": s.url,
            }
            for s in signals
        ]
        result = self.llm.complete_json(
            run_id=run_id,
            agent_name=self.name,
            system=SYNTHESIS_SYSTEM,
            user=f"Synthesize these {len(signals)} signals:\n{payload}",
            model=self.settings.gemini_model,
        )
        return self._to_pain_points(result, signals)

    def _to_pain_points(self, result: list | dict, signals: list[RawSignal]) -> list[PainPoint]:
        items = result if isinstance(result, list) else result.get("pain_points", [])
        pain_points: list[PainPoint] = []
        for item in items:
            quotes = item.get("raw_quotes") or [item.get("title", "")]
            source_tags = item.get("source_tags") or ["synthesis"]
            primary_source = self._map_source(source_tags[0] if source_tags else "synthesis")
            title = item.get("title", "Untitled pain point")
            pain_points.append(
                PainPoint(
                    id=self._stable_id(title),
                    title=title,
                    source=primary_source,
                    frequency=max(1, len(quotes)),
                    urgency=float(item.get("urgency", 0.5)),
                    category=item.get("category", "other"),
                    raw_quotes=quotes[:3],
                    metadata={"source_tags": source_tags},
                )
            )
        return pain_points or self._demo_synthesize(signals)

    @staticmethod
    def _stable_id(title: str) -> str:
        return hashlib.sha256(title.lower().encode()).hexdigest()[:12]

    @staticmethod
    def _map_source(tag: str) -> Source:
        mapping = {
            "hackernews": Source.HACKERNEWS,
            "hn": Source.HACKERNEWS,
            "producthunt": Source.PRODUCTHUNT,
            "product hunt": Source.PRODUCTHUNT,
        }
        return mapping.get(tag.lower(), Source.SYNTHESIS)

    def _demo_synthesize(self, signals: list[RawSignal]) -> list[PainPoint]:
        clusters: dict[str, list[RawSignal]] = {}
        for signal in signals:
            key = signal.text[:40].lower()
            clusters.setdefault(key, []).append(signal)

        pain_points: list[PainPoint] = []
        templates = [
            ("Freelancer client portal gap", "productivity", 0.82),
            ("Overpriced invoicing for solos", "finance", 0.76),
            ("Lightweight CRM without Salesforce tax", "crm", 0.71),
            ("Calendly-bloat scheduling alternative", "scheduling", 0.68),
            ("Slack-to-tasks without Jira overhead", "productivity", 0.74),
        ]
        for idx, (title, category, urgency) in enumerate(templates[: min(5, len(clusters))]):
            group = list(clusters.values())[idx % len(clusters)]
            pain_points.append(
                PainPoint(
                    id=str(uuid.uuid4())[:12],
                    title=title,
                    source=group[0].source,
                    frequency=len(group),
                    urgency=urgency,
                    category=category,
                    raw_quotes=[g.text for g in group[:3]],
                    metadata={"demo": True},
                )
            )
        return pain_points
