from __future__ import annotations

import json
from typing import Any

from swarm.config import Settings


class MemoryBus:
    """Shared memory bus between agents. In-memory by default, Redis when configured."""

    def __init__(self, settings: Settings) -> None:
        self._local: dict[str, str] = {}
        self._redis = None
        if settings.redis_url:
            try:
                import redis

                self._redis = redis.from_url(settings.redis_url, decode_responses=True)
                self._redis.ping()
            except Exception:
                self._redis = None

    def set(self, key: str, value: Any, namespace: str = "swarm") -> None:
        full_key = f"{namespace}:{key}"
        payload = json.dumps(value, default=str)
        if self._redis:
            self._redis.set(full_key, payload)
        self._local[full_key] = payload

    def get(self, key: str, namespace: str = "swarm") -> Any | None:
        full_key = f"{namespace}:{key}"
        payload = None
        if self._redis:
            payload = self._redis.get(full_key)
        if payload is None:
            payload = self._local.get(full_key)
        if payload is None:
            return None
        return json.loads(payload)

    def append_list(self, key: str, item: Any, namespace: str = "swarm") -> None:
        existing = self.get(key, namespace) or []
        existing.append(item)
        self.set(key, existing, namespace)
