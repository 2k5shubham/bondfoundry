"""Write the eval run report to JSON + an HTML summary."""

from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .harness import EvalRun

_DEFAULT_RESULTS_DIR = Path("evals/results")
_TEMPLATE_DIR = Path(__file__).parent / "templates"


def _env() -> Environment:
    return Environment(
        loader=FileSystemLoader(_TEMPLATE_DIR),
        autoescape=select_autoescape(["html"]),
    )


def write_report(run: EvalRun, results_dir: Path | None = None) -> Path:
    base = (results_dir or _DEFAULT_RESULTS_DIR) / run.run_id
    base.mkdir(parents=True, exist_ok=True)

    json_path = base / "report.json"
    json_path.write_text(
        json.dumps(run.to_dict(), indent=2, sort_keys=True, default=str),
        encoding="utf-8",
    )

    html_path = base / "report.html"
    template = _env().get_template("report.html.j2")
    html_path.write_text(template.render(run=run.to_dict()), encoding="utf-8")

    # Convenience symlink to the latest run (idempotent).
    latest = (results_dir or _DEFAULT_RESULTS_DIR) / "latest"
    if latest.is_symlink() or latest.exists():
        try:
            latest.unlink()
        except OSError:
            pass
    try:
        latest.symlink_to(run.run_id)
    except OSError:
        # Filesystems without symlinks (Docker volumes on some hosts) — skip.
        pass

    return base
