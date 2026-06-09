from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from swarm.agents.base import BaseAgent, DemoSignals
from swarm.models import RawSignal, ResearchConfig, Source

PAIN_KEYWORDS = (
    "wish",
    "frustrat",
    "hate",
    "expensive",
    "alternative",
    "looking for",
    "need",
    "problem",
    "painful",
    "manual",
    "spreadsheet",
    "bloated",
    "complex",
    "simpler",
    "missing",
    "lack",
)

POSTS_QUERY = """
query Posts($first: Int!, $postedAfter: DateTime) {
  posts(first: $first, order: RANKING, postedAfter: $postedAfter) {
    edges {
      node {
        name
        tagline
        description
        votesCount
        commentsCount
        url
      }
    }
  }
}
"""


class ProductHuntAgent(BaseAgent):
    name = "producthunt"

    def collect(self, config: ResearchConfig, run_id: str) -> list[RawSignal]:
        if self.settings.demo_mode or not (
            self.settings.producthunt_client_id and self.settings.producthunt_client_secret
        ):
            return [s for s in DemoSignals.all() if s.source == Source.PRODUCTHUNT]

        token = self._get_access_token()
        posted_after = (
            datetime.now(timezone.utc) - timedelta(hours=config.lookback_hours)
        ).isoformat()

        data = self._graphql(
            token,
            POSTS_QUERY,
            {"first": 50, "postedAfter": posted_after},
        )
        signals: list[RawSignal] = []
        for edge in data.get("posts", {}).get("edges", []):
            node = edge.get("node", {})
            name = node.get("name", "")
            tagline = node.get("tagline", "")
            description = (node.get("description") or "")[:500]
            combined = f"{name} — {tagline} {description}".lower()
            if not any(kw in combined for kw in PAIN_KEYWORDS):
                continue
            text = f"{name}: {tagline}"
            if description:
                text = f"{text} — {description[:200]}"
            engagement = (node.get("votesCount") or 0) + (node.get("commentsCount") or 0)
            signals.append(
                RawSignal(
                    text=text,
                    source=Source.PRODUCTHUNT,
                    url=node.get("url"),
                    engagement=engagement,
                )
            )
        return signals

    def _get_access_token(self) -> str:
        import httpx

        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                "https://api.producthunt.com/v2/oauth/token",
                json={
                    "client_id": self.settings.producthunt_client_id,
                    "client_secret": self.settings.producthunt_client_secret,
                    "grant_type": "client_credentials",
                },
            )
            response.raise_for_status()
            return response.json()["access_token"]

    def _graphql(self, token: str, query: str, variables: dict) -> dict:
        import httpx

        delays = [0.5, 1.0, 2.0, 4.0]
        last_error: Exception | None = None
        with httpx.Client(timeout=30.0) as client:
            for attempt, delay in enumerate(delays):
                try:
                    response = client.post(
                        "https://api.producthunt.com/v2/api/graphql",
                        headers={"Authorization": f"Bearer {token}"},
                        json={"query": query, "variables": variables},
                    )
                    if response.status_code == 429:
                        time.sleep(delay + 0.5)
                        continue
                    response.raise_for_status()
                    body = response.json()
                    if "errors" in body:
                        raise RuntimeError(body["errors"])
                    return body.get("data", {})
                except Exception as exc:
                    last_error = exc
                    if attempt < len(delays) - 1:
                        time.sleep(delay + 0.5)
        raise RuntimeError(f"{self.name} GraphQL failed: {last_error}")
