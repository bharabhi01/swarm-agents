from __future__ import annotations

import hashlib
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Generator


class ObservabilityStore:
    def __init__(self, db_path: str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_calls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    model TEXT,
                    input_tokens INTEGER DEFAULT 0,
                    output_tokens INTEGER DEFAULT 0,
                    latency_ms REAL NOT NULL,
                    output_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def hash_output(output: str) -> str:
        return hashlib.sha256(output.encode()).hexdigest()[:16]

    def log_call(
        self,
        *,
        run_id: str,
        agent_name: str,
        model: str | None,
        input_tokens: int,
        output_tokens: int,
        latency_ms: float,
        output: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO agent_calls
                (run_id, agent_name, model, input_tokens, output_tokens, latency_ms, output_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    agent_name,
                    model,
                    input_tokens,
                    output_tokens,
                    latency_ms,
                    self.hash_output(output),
                    datetime.utcnow().isoformat(),
                ),
            )

    def total_tokens_for_run(self, run_id: str) -> tuple[int, int]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT COALESCE(SUM(input_tokens), 0), COALESCE(SUM(output_tokens), 0)
                FROM agent_calls WHERE run_id = ?
                """,
                (run_id,),
            ).fetchone()
        return int(row[0]), int(row[1])


@contextmanager
def track_agent_call(
    store: ObservabilityStore,
    *,
    run_id: str,
    agent_name: str,
    model: str | None = None,
) -> Generator[dict[str, int | str], None, None]:
    start = time.perf_counter()
    usage: dict[str, int | str] = {"input_tokens": 0, "output_tokens": 0, "output": ""}
    try:
        yield usage
    finally:
        latency_ms = (time.perf_counter() - start) * 1000
        store.log_call(
            run_id=run_id,
            agent_name=agent_name,
            model=model,
            input_tokens=int(usage.get("input_tokens", 0)),
            output_tokens=int(usage.get("output_tokens", 0)),
            latency_ms=latency_ms,
            output=str(usage.get("output", "")),
        )
