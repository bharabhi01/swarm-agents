from __future__ import annotations

import json
from pathlib import Path

import typer
from dotenv import load_dotenv
from rich.console import Console

from swarm.config import get_settings
from swarm.models import PainPoint
from swarm.orchestrator import SwarmOrchestrator

load_dotenv()

app = typer.Typer(
    name="swarm",
    help="Autonomous SaaS discovery and shipping agent pipeline",
    no_args_is_help=True,
)
console = Console()


@app.command("run")
def run_pipeline(
    auto_approve: bool = typer.Option(
        False,
        "--auto-approve",
        help="Skip interactive human gate (approve top N automatically)",
    ),
) -> None:
    """Run the full Layer 1→2 pipeline with human gate."""
    settings = get_settings()
    if settings.use_demo_mode():
        console.print("[yellow]Running in demo mode (no API keys or SWARM_DEMO_MODE=1)[/yellow]")

    orchestrator = SwarmOrchestrator(settings)
    result = orchestrator.run_pipeline(auto_approve=auto_approve)

    console.print(f"\n[green]Pipeline complete[/green] — run_id: {result.run_id}")
    console.print(f"  Pain points: {len(result.pain_points)}")
    console.print(f"  Ranked ideas: {len(result.ranked_ideas)}")
    console.print(f"  Approved: {len(result.approved_idea_ids)}")
    if result.errors:
        console.print(f"  [red]Errors: {result.errors}[/red]")
    console.print(f"  Output: data/runs/{result.run_id}/pipeline_result.json")


@app.command("research")
def run_research() -> None:
    """Run Layer 1 research + synthesis only."""
    settings = get_settings()
    orchestrator = SwarmOrchestrator(settings)
    pain_points = orchestrator.run_research_only()

    console.print(f"[green]Found {len(pain_points)} pain points:[/green]")
    for pp in pain_points:
        console.print(f"  • [{pp.category}] {pp.title} (urgency={pp.urgency:.2f})")


@app.command("score")
def run_score(
    input_file: Path = typer.Argument(
        ...,
        help="JSON file with pain_points array (from a previous run)",
    ),
) -> None:
    """Run Layer 2 scoring on existing pain points."""
    settings = get_settings()
    data = json.loads(input_file.read_text())
    pain_points = [PainPoint.model_validate(p) for p in data.get("pain_points", data)]

    orchestrator = SwarmOrchestrator(settings)
    ranked = orchestrator.run_scoring_only(pain_points)

    from swarm.gates.human import HumanGate

    HumanGate(console).gate_1_approve_ideas(ranked, top_n=settings.human_gate_top_n, auto_approve=True)


@app.command("status")
def status() -> None:
    """Show configuration and API key availability."""
    settings = get_settings()
    checks = {
        "Demo mode": settings.use_demo_mode(),
        "Gemini API": bool(settings.gemini_api_key),
        "Hacker News": "no key needed (Algolia API)",
        "Product Hunt": bool(
            settings.producthunt_client_id and settings.producthunt_client_secret
        ),
        "Redis": bool(settings.redis_url),
    }
    console.print("[bold]Swarm Agents Status[/bold]\n")
    console.print(f"  [cyan]→[/cyan] Gemini model: {settings.gemini_model}")
    for name, ok in checks.items():
        if isinstance(ok, str):
            console.print(f"  [green]✓[/green] {name} — {ok}")
            continue
        icon = "[green]✓[/green]" if ok else "[dim]✗[/dim]"
        console.print(f"  {icon} {name}")


if __name__ == "__main__":
    app()
