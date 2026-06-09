from __future__ import annotations

from swarm.agents.base import BaseAgent, DemoSignals
from swarm.models import RawSignal, ResearchConfig, Source


class TwitterAgent(BaseAgent):
    name = "twitter"

    def collect(self, config: ResearchConfig, run_id: str) -> list[RawSignal]:
        if self.settings.use_demo_mode() or not self.settings.twitter_bearer_token:
            return [s for s in DemoSignals.all() if s.source == Source.TWITTER]

        signals: list[RawSignal] = []
        headers = {"Authorization": f"Bearer {self.settings.twitter_bearer_token}"}

        for query in config.twitter_queries:
            url = "https://api.twitter.com/2/tweets/search/recent"
            params = {
                "query": query,
                "max_results": 20,
                "tweet.fields": "public_metrics,created_at",
            }
            response = self._backoff_get(url, headers=headers, params=params)
            data = response.json()
            for tweet in data.get("data", []):
                metrics = tweet.get("public_metrics", {})
                engagement = (
                    metrics.get("like_count", 0)
                    + metrics.get("retweet_count", 0)
                    + metrics.get("reply_count", 0)
                )
                signals.append(
                    RawSignal(
                        text=tweet["text"],
                        source=Source.TWITTER,
                        url=f"https://x.com/i/web/status/{tweet['id']}",
                        engagement=engagement,
                    )
                )
        return signals
