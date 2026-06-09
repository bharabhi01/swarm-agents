from __future__ import annotations

from swarm.agents.base import BaseAgent, DemoSignals
from swarm.models import RawSignal, ResearchConfig, Source


class TrendsAgent(BaseAgent):
    name = "trends"

    def collect(self, config: ResearchConfig, run_id: str) -> list[RawSignal]:
        if self.settings.use_demo_mode() or not self.settings.serpapi_key:
            return [s for s in DemoSignals.all() if s.source == Source.TRENDS]

        signals: list[RawSignal] = []
        for query in config.trend_queries:
            url = "https://serpapi.com/search.json"
            params = {
                "engine": "google",
                "q": query,
                "api_key": self.settings.serpapi_key,
                "num": 10,
            }
            response = self._backoff_get(url, params=params)
            data = response.json()
            for result in data.get("organic_results", [])[:5]:
                snippet = result.get("snippet", "")
                if not snippet:
                    continue
                signals.append(
                    RawSignal(
                        text=f"{query}: {snippet}",
                        source=Source.TRENDS,
                        url=result.get("link"),
                        engagement=0,
                    )
                )
        return signals
