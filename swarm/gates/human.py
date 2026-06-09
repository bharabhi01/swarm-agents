from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from swarm.models import RankedIdea


class HumanGate:
    """Human-in-the-loop approval gates per PRD."""

    def __init__(self, console: Console | None = None) -> None:
        self.console = console or Console()

    def gate_1_approve_ideas(
        self,
        ranked: list[RankedIdea],
        top_n: int = 3,
        auto_approve: bool = False,
    ) -> list[str]:
        """Human Gate 1: Review ranked leaderboard, approve top ideas."""
        self._print_leaderboard(ranked)

        if auto_approve:
            approved = [r.pain_point.id for r in ranked[:top_n]]
            self.console.print(
                f"[yellow]Auto-approve mode:[/yellow] approving top {len(approved)} ideas."
            )
            return approved

        self.console.print(
            Panel(
                f"[bold]Human Gate 1[/bold]: Review the leaderboard above.\n"
                f"Approve up to {top_n} ideas to pass to the build phase.\n"
                "Enter comma-separated ranks (e.g. 1,2,3) or 'all' for top N, or 'skip' to abort.",
                title="Approval Required",
                border_style="yellow",
            )
        )
        choice = input("Your selection: ").strip().lower()

        if choice == "skip":
            return []

        if choice == "all":
            return [r.pain_point.id for r in ranked[:top_n]]

        try:
            ranks = [int(x.strip()) for x in choice.split(",") if x.strip()]
            approved: list[str] = []
            for rank in ranks:
                if 1 <= rank <= len(ranked):
                    approved.append(ranked[rank - 1].pain_point.id)
            return approved[:top_n]
        except ValueError:
            self.console.print("[red]Invalid input. No ideas approved.[/red]")
            return []

    def _print_leaderboard(self, ranked: list[RankedIdea]) -> None:
        table = Table(title="Ranked SaaS Ideas Leaderboard", show_lines=True)
        table.add_column("Rank", style="cyan", justify="right")
        table.add_column("Title", style="bold")
        table.add_column("Score", justify="right")
        table.add_column("Confidence", justify="right")
        table.add_column("Category")
        table.add_column("Rationale", max_width=40)

        for idx, idea in enumerate(ranked, start=1):
            table.add_row(
                str(idx),
                idea.pain_point.title,
                f"{idea.composite_score:.2f}",
                f"{idea.confidence:.2f}",
                idea.pain_point.category,
                idea.rationale or "—",
            )
        self.console.print(table)
