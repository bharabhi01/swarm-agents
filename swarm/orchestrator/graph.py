from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from langgraph.graph import END, StateGraph

from swarm.agents import (
    HackerNewsAgent,
    ProductHuntAgent,
    ScoringAgent,
    SynthesisAgent,
)
from swarm.config import Settings
from swarm.gates.human import HumanGate
from swarm.memory import MemoryBus
from swarm.models import PainPoint, PipelineState, RankedIdea, ResearchConfig
from swarm.observability import ObservabilityStore
from swarm.orchestrator.state import GraphState


class SwarmOrchestrator:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()
        self.store = ObservabilityStore(self.settings.observability_db)
        self.memory = MemoryBus(self.settings)
        self.gate = HumanGate()
        self.research_config = ResearchConfig()
        self._graph = self._build_graph()

    def _build_graph(self):
        graph = StateGraph(GraphState)

        graph.add_node("research", self._research_node)
        graph.add_node("synthesis", self._synthesis_node)
        graph.add_node("scoring", self._scoring_node)
        graph.add_node("human_gate_1", self._human_gate_1_node)
        graph.add_node("persist", self._persist_node)

        graph.set_entry_point("research")
        graph.add_edge("research", "synthesis")
        graph.add_edge("synthesis", "scoring")
        graph.add_edge("scoring", "human_gate_1")
        graph.add_edge("human_gate_1", "persist")
        graph.add_edge("persist", END)

        return graph.compile()

    def run_pipeline(self, *, auto_approve: bool = False) -> PipelineState:
        run_id = datetime.utcnow().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
        initial: GraphState = {
            "run_id": run_id,
            "pain_points": [],
            "ranked_ideas": [],
            "approved_idea_ids": [],
            "gate_1_passed": False,
            "errors": [],
            "auto_approve": auto_approve,
        }
        final = self._graph.invoke(initial)
        return PipelineState(
            run_id=final["run_id"],
            pain_points=final["pain_points"],
            ranked_ideas=final["ranked_ideas"],
            approved_idea_ids=final["approved_idea_ids"],
            gate_1_passed=final["gate_1_passed"],
            errors=final["errors"],
        )

    def run_research_only(self) -> list[PainPoint]:
        run_id = uuid.uuid4().hex[:8]
        signals = self._collect_signals(run_id)
        synthesis = SynthesisAgent(self.settings, self.store)
        return synthesis.synthesize(signals, run_id)

    def run_scoring_only(self, pain_points: list[PainPoint]) -> list[RankedIdea]:
        run_id = uuid.uuid4().hex[:8]
        scoring = ScoringAgent(self.settings, self.store)
        return scoring.rank(pain_points, run_id)

    def _research_node(self, state: GraphState) -> dict[str, Any]:
        signals = self._collect_signals(state["run_id"])
        self.memory.set(f"{state['run_id']}:raw_signals", [s.model_dump() for s in signals])
        return {"errors": []}

    def _synthesis_node(self, state: GraphState) -> dict[str, Any]:
        raw = self.memory.get(f"{state['run_id']}:raw_signals") or []
        from swarm.models import RawSignal

        signals = [RawSignal.model_validate(s) for s in raw]
        synthesis = SynthesisAgent(self.settings, self.store)
        try:
            pain_points = synthesis.synthesize(signals, state["run_id"])
        except Exception as exc:
            return {"pain_points": [], "errors": [f"synthesis failed: {exc}"]}
        return {"pain_points": pain_points}

    def _scoring_node(self, state: GraphState) -> dict[str, Any]:
        scoring = ScoringAgent(self.settings, self.store)
        try:
            ranked = scoring.rank(state["pain_points"], state["run_id"])
        except Exception as exc:
            return {"ranked_ideas": [], "errors": [f"scoring failed: {exc}"]}
        return {"ranked_ideas": ranked}

    def _human_gate_1_node(self, state: GraphState) -> dict[str, Any]:
        approved = self.gate.gate_1_approve_ideas(
            state["ranked_ideas"],
            top_n=self.settings.human_gate_top_n,
            auto_approve=state["auto_approve"],
        )
        return {
            "approved_idea_ids": approved,
            "gate_1_passed": len(approved) > 0,
        }

    def _persist_node(self, state: GraphState) -> dict[str, Any]:
        out_dir = Path(self.settings.output_dir) / state["run_id"]
        out_dir.mkdir(parents=True, exist_ok=True)

        payload = {
            "run_id": state["run_id"],
            "pain_points": [p.model_dump() for p in state["pain_points"]],
            "ranked_ideas": [r.model_dump() for r in state["ranked_ideas"]],
            "approved_idea_ids": state["approved_idea_ids"],
            "gate_1_passed": state["gate_1_passed"],
            "errors": state["errors"],
        }
        (out_dir / "pipeline_result.json").write_text(json.dumps(payload, indent=2, default=str))

        inp, out = self.store.total_tokens_for_run(state["run_id"])
        (out_dir / "cost_summary.json").write_text(
            json.dumps({"input_tokens": inp, "output_tokens": out}, indent=2)
        )
        return {}

    def _collect_signals(self, run_id: str):
        from swarm.models import RawSignal

        agents = [
            HackerNewsAgent(self.settings),
            ProductHuntAgent(self.settings),
        ]
        all_signals: list[RawSignal] = []
        errors: list[str] = []

        for agent in agents:
            try:
                signals = agent.collect(self.research_config, run_id)
                all_signals.extend(signals)
            except Exception as exc:
                errors.append(f"{agent.name}: {exc}")

        if errors:
            self.memory.set(f"{run_id}:research_errors", errors)
        return all_signals
