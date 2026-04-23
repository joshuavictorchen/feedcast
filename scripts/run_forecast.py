"""Command-line entrypoint for generating the latest feeding forecast report."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
os.chdir(REPO_ROOT)

from feedcast.agent_runner import DEFAULT_EFFORT
from feedcast.pipeline import main


def cli() -> None:
    """Parse CLI arguments and run the forecast pipeline."""
    parser = argparse.ArgumentParser(
        description="Forecast Silas's next 24 hours of bottle feeds."
    )
    parser.add_argument(
        "--export-path",
        type=Path,
        default=None,
        help="Optional explicit export CSV. Defaults to the latest matching file.",
    )
    parser.add_argument(
        "--agent",
        choices=["claude", "codex"],
        default="claude",
        help="Agent CLI to use (default: claude).",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Override the agent's default model (e.g. claude-sonnet-4-6).",
    )
    parser.add_argument(
        "--effort",
        default=DEFAULT_EFFORT,
        help=(
            "Reasoning effort forwarded to the agent CLI "
            f"(default: {DEFAULT_EFFORT})."
        ),
    )
    parser.add_argument(
        "--skip-tuning",
        action="store_true",
        help="Skip agent model tuning.",
    )
    parser.add_argument(
        "--skip-insights",
        action="store_true",
        help="Skip agent trend insights.",
    )
    parser.add_argument(
        "--skip-agent-inference",
        action="store_true",
        help="Skip agent inference forecast.",
    )
    parser.add_argument(
        "--no-agents",
        action="store_true",
        help="Skip all agent steps (equivalent to --skip-tuning --skip-insights --skip-agent-inference).",
    )
    args = parser.parse_args()

    logging.basicConfig(
        format="%(asctime)s %(message)s",
        datefmt="%H:%M:%S",
        level=logging.INFO,
    )

    main(
        export_path=args.export_path,
        agent=args.agent,
        model=args.model,
        effort=args.effort,
        skip_tuning=args.skip_tuning or args.no_agents,
        skip_insights=args.skip_insights or args.no_agents,
        skip_agent_inference=args.skip_agent_inference or args.no_agents,
    )


if __name__ == "__main__":
    cli()
