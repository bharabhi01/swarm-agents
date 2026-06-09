from __future__ import annotations

from swarm.agents.base import BaseAgent, DemoSignals
from swarm.models import RawSignal, ResearchConfig, Source


class HackerNewsAgent(BaseAgent):
    name = "hackernews"

    def collect(self, config: ResearchConfig, run_id: str) -> list[RawSignal]:
        if self.settings.demo_mode:
            return [s for s in DemoSignals.all() if s.source == Source.HACKERNEWS]

        signals: list[RawSignal] = []
        base = "https://hn.algolia.com/api/v1/search"

        for query in config.hn_queries:
            params = {
                "query": query,
                "tags": "story",
                "numericFilters": "created_at_i>{}".format(
                    int(__import__("time").time()) - config.lookback_hours * 3600
                ),
            }
            response = self._backoff_get(base, params=params)
            data = response.json()
            for hit in data.get("hits", [])[:15]:
                title = hit.get("title") or hit.get("story_title") or ""
                if not title:
                    continue
                signals.append(
                    RawSignal(
                        text=title,
                        source=Source.HACKERNEWS,
                        url=hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                        engagement=hit.get("points", 0) or 0,
                    )
                )
        return signals
