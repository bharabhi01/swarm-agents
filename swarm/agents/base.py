from __future__ import annotations

import random
import time
from abc import ABC, abstractmethod

import httpx

from swarm.config import Settings
from swarm.models import RawSignal, ResearchConfig, Source


class BaseAgent(ABC):
    name: str = "base"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @abstractmethod
    def collect(self, config: ResearchConfig, run_id: str) -> list[RawSignal]:
        ...

    def _backoff_get(self, url: str, **kwargs) -> httpx.Response:
        """HTTP GET with exponential backoff and jitter."""
        delays = [0.5, 1.0, 2.0, 4.0]
        last_error: Exception | None = None
        with httpx.Client(timeout=30.0) as client:
            for attempt, delay in enumerate(delays):
                try:
                    response = client.get(url, **kwargs)
                    if response.status_code == 429:
                        time.sleep(delay + random.uniform(0, 0.5))
                        continue
                    response.raise_for_status()
                    return response
                except Exception as exc:
                    last_error = exc
                    if attempt < len(delays) - 1:
                        time.sleep(delay + random.uniform(0, 0.5))
        raise RuntimeError(f"{self.name} request failed: {last_error}")


class DemoSignals:
    """Curated pain-point signals for offline demo mode."""

    @staticmethod
    def all() -> list[RawSignal]:
        return [
            RawSignal(
                text="Ask HN: Who has built a dead-simple appointment scheduler that doesn't feel like Calendly bloat?",
                source=Source.HACKERNEWS,
                url="https://news.ycombinator.com/item?id=demo1",
                engagement=201,
            ),
            RawSignal(
                text="Show HN: I built a micro-SaaS for contract redlining but users keep asking for e-sign — clear upsell pain.",
                source=Source.HACKERNEWS,
                url="https://news.ycombinator.com/item?id=demo2",
                engagement=118,
            ),
            RawSignal(
                text="Ask HN: What's the best lightweight CRM for a 3-person startup that isn't Salesforce?",
                source=Source.HACKERNEWS,
                url="https://news.ycombinator.com/item?id=demo3",
                engagement=156,
            ),
            RawSignal(
                text="ClientFlow: A simple client portal for freelancers tired of $50/mo tools — share files, invoices, and status in one place.",
                source=Source.PRODUCTHUNT,
                url="https://www.producthunt.com/posts/clientflow-demo",
                engagement=312,
            ),
            RawSignal(
                text="InvoiceLite: Stripe invoicing is too barebones, FreshBooks too expensive — flat $9/mo for solo consultants.",
                source=Source.PRODUCTHUNT,
                url="https://www.producthunt.com/posts/invoicelite-demo",
                engagement=189,
            ),
            RawSignal(
                text="TaskBridge: Turn Slack threads into actionable tasks without another Jira — teams hate context switching.",
                source=Source.PRODUCTHUNT,
                url="https://www.producthunt.com/posts/taskbridge-demo",
                engagement=245,
            ),
            RawSignal(
                text="Ask HN: Alternatives to expensive project management — we want Notion-lite for ops, not enterprise bloat.",
                source=Source.HACKERNEWS,
                url="https://news.ycombinator.com/item?id=demo4",
                engagement=94,
            ),
            RawSignal(
                text="TimeBox: Every time-tracking app punishes you for more than 3 clients. Flat pricing for agencies.",
                source=Source.PRODUCTHUNT,
                url="https://www.producthunt.com/posts/timebox-demo",
                engagement=167,
            ),
        ]
