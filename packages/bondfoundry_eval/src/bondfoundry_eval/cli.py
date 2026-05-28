"""CLI: ``bondfoundry-eval``."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import click

from .harness import load_battery, run_battery
from .report import write_report


@click.group()
def main() -> None:
    """BondFoundry eval harness."""


@main.command()
@click.option(
    "--battery",
    "battery_paths",
    multiple=True,
    type=click.Path(exists=True),
    help="YAML battery files to load (repeatable).",
)
@click.option(
    "--agent-url",
    default="http://localhost:9000",
    help="Base URL of the running bondfoundry-agent service.",
)
@click.option(
    "--model",
    default="claude-opus-4-7",
    help="Model label recorded in the report.",
)
@click.option(
    "--portfolio",
    "portfolio_ids",
    multiple=True,
    help="Portfolio scope for each chat session (repeatable).",
)
@click.option(
    "--results-dir",
    type=click.Path(),
    default="evals/results",
    help="Directory under which to write report.json + report.html.",
)
def run(
    battery_paths: tuple[str, ...],
    agent_url: str,
    model: str,
    portfolio_ids: tuple[str, ...],
    results_dir: str,
) -> None:
    """Run the supplied batteries against a live agent service."""
    cases = []
    for p in battery_paths:
        cases.extend(load_battery(Path(p)))
    if not cases:
        raise click.UsageError("no cases loaded — pass at least one --battery")

    eval_run = asyncio.run(
        run_battery(
            cases,
            agent_url=agent_url.rstrip("/"),
            model=model,
            portfolio_ids=list(portfolio_ids),
        )
    )
    out = write_report(eval_run, results_dir=Path(results_dir))
    summary = {
        "run_id": eval_run.run_id,
        "pass_rate": eval_run.pass_count / max(eval_run.case_count, 1),
        "by_dimension": {
            k: {"passed": v.passed, "total": v.total, "pass_rate": v.pass_rate}
            for k, v in eval_run.by_dimension.items()
        },
        "report_dir": str(out),
    }
    click.echo(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
