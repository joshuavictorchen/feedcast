"""Tests for reusable agent invocation and forecast validation."""

from __future__ import annotations

import io
import json
import subprocess
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

from feedcast.agent_runner import invoke_agent, validate_agent_forecast


def _fake_proc(returncode: int = 0, stdout: str = "") -> MagicMock:
    """Return a MagicMock standing in for subprocess.Popen."""
    proc = MagicMock(spec=subprocess.Popen)
    proc.stdout = io.StringIO(stdout)
    proc.returncode = returncode
    proc.wait.return_value = returncode
    return proc


class InvokeAgentTests(unittest.TestCase):
    """Agent CLI invocation behavior."""

    def test_invoke_agent_renders_prompt_and_dispatches_claude(self) -> None:
        """Prompt placeholders should be rendered before dispatch."""
        with tempfile.TemporaryDirectory(
            prefix="feedcast-agent-runner-test-"
        ) as temp_dir:
            prompt_path = Path(temp_dir) / "prompt.md"
            prompt_path.write_text(
                "Hello {{name}} from {{place}}.\n",
                encoding="utf-8",
            )

            with patch(
                "feedcast.agent_runner.subprocess.Popen",
                return_value=_fake_proc(),
            ) as popen_mock:
                invoke_agent(
                    "claude",
                    prompt_path,
                    {"name": "Silas", "place": "home"},
                    timeout=123,
                )

        command = popen_mock.call_args.args[0]
        self.assertEqual(
            command,
            [
                "claude",
                "--model", "claude-opus-4-7",
                "--effort", "xhigh",
                "-p",
                "Hello Silas from home.\n",
            ],
        )
        popen_mock.return_value.wait.assert_called_with(timeout=123)

    def test_invoke_agent_forwards_model_and_effort_overrides(self) -> None:
        """Caller-supplied model and effort land in the command."""
        with tempfile.TemporaryDirectory(
            prefix="feedcast-agent-runner-test-"
        ) as temp_dir:
            prompt_path = Path(temp_dir) / "prompt.md"
            prompt_path.write_text("hi\n", encoding="utf-8")

            with patch(
                "feedcast.agent_runner.subprocess.Popen",
                return_value=_fake_proc(),
            ) as popen_mock:
                invoke_agent(
                    "claude",
                    prompt_path,
                    {},
                    model="claude-sonnet-4-6",
                    effort="medium",
                )

        command = popen_mock.call_args.args[0]
        self.assertIn("claude-sonnet-4-6", command)
        self.assertIn("medium", command)

    def test_invoke_agent_dispatches_codex_with_effort(self) -> None:
        """Codex invocation embeds effort in the -c override."""
        with tempfile.TemporaryDirectory(
            prefix="feedcast-agent-runner-test-"
        ) as temp_dir:
            prompt_path = Path(temp_dir) / "prompt.md"
            prompt_path.write_text("hi\n", encoding="utf-8")

            with patch(
                "feedcast.agent_runner.subprocess.Popen",
                return_value=_fake_proc(),
            ) as popen_mock:
                invoke_agent("codex", prompt_path, {})

        command = popen_mock.call_args.args[0]
        self.assertEqual(command[0], "codex")
        self.assertEqual(command[1], "exec")
        self.assertIn("gpt-5.4", command)
        self.assertIn('model_reasoning_effort="xhigh"', command)

    def test_invoke_agent_raises_on_nonzero_exit(self) -> None:
        """Non-zero return code surfaces as a RuntimeError."""
        with tempfile.TemporaryDirectory(
            prefix="feedcast-agent-runner-test-"
        ) as temp_dir:
            prompt_path = Path(temp_dir) / "prompt.md"
            prompt_path.write_text("hi\n", encoding="utf-8")

            with patch(
                "feedcast.agent_runner.subprocess.Popen",
                return_value=_fake_proc(returncode=2),
            ):
                with self.assertRaisesRegex(RuntimeError, "exit code 2"):
                    invoke_agent("claude", prompt_path, {})

    def test_invoke_agent_raises_on_timeout(self) -> None:
        """TimeoutExpired from wait() becomes a RuntimeError after kill."""
        with tempfile.TemporaryDirectory(
            prefix="feedcast-agent-runner-test-"
        ) as temp_dir:
            prompt_path = Path(temp_dir) / "prompt.md"
            prompt_path.write_text("hi\n", encoding="utf-8")

            proc = _fake_proc()
            proc.wait.side_effect = [
                subprocess.TimeoutExpired(cmd="claude", timeout=1),
                0,
            ]

            with patch(
                "feedcast.agent_runner.subprocess.Popen",
                return_value=proc,
            ):
                with self.assertRaisesRegex(RuntimeError, "exceeded"):
                    invoke_agent("claude", prompt_path, {}, timeout=1)

            proc.kill.assert_called_once()

    def test_invoke_agent_rejects_missing_context(self) -> None:
        """Missing placeholders should fail before invoking the CLI."""
        with tempfile.TemporaryDirectory(
            prefix="feedcast-agent-runner-test-"
        ) as temp_dir:
            prompt_path = Path(temp_dir) / "prompt.md"
            prompt_path.write_text("Hello {{name}}.\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "unresolved placeholders"):
                invoke_agent("claude", prompt_path, {})


class ValidateAgentForecastTests(unittest.TestCase):
    """Forecast payload validation behavior."""

    def test_validate_agent_forecast_returns_points(self) -> None:
        """A valid payload should deserialize into forecast points."""
        with tempfile.TemporaryDirectory(
            prefix="feedcast-agent-runner-test-"
        ) as temp_dir:
            forecast_path = Path(temp_dir) / "forecast.json"
            forecast_path.write_text(
                json.dumps(
                    {
                        "feeds": [
                            {"time": "2026-03-25T03:00:00", "volume_oz": 3.5},
                            {"time": "2026-03-25T06:30:00", "volume_oz": 4.0},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            points = validate_agent_forecast(
                forecast_path,
                latest_activity_time=datetime(2026, 3, 25, 0, 0, 0),
            )

        self.assertEqual(len(points), 2)
        self.assertEqual(points[0].gap_hours, 3.0)
        self.assertEqual(points[1].gap_hours, 3.5)

    def test_validate_agent_forecast_rejects_non_increasing_times(self) -> None:
        """Forecast times must be strictly increasing after the cutoff."""
        with tempfile.TemporaryDirectory(
            prefix="feedcast-agent-runner-test-"
        ) as temp_dir:
            forecast_path = Path(temp_dir) / "forecast.json"
            forecast_path.write_text(
                json.dumps(
                    {
                        "feeds": [
                            {"time": "2026-03-25T03:00:00", "volume_oz": 3.5},
                            {"time": "2026-03-25T02:30:00", "volume_oz": 4.0},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(RuntimeError, "strictly increasing"):
                validate_agent_forecast(
                    forecast_path,
                    latest_activity_time=datetime(2026, 3, 25, 0, 0, 0),
                )

    def test_validate_agent_forecast_filters_beyond_horizon(self) -> None:
        """Points beyond the horizon window are filtered out with a warning."""
        with tempfile.TemporaryDirectory(
            prefix="feedcast-agent-runner-test-"
        ) as temp_dir:
            forecast_path = Path(temp_dir) / "forecast.json"
            # Cutoff at midnight, horizon 24h. Third point is at +25h.
            forecast_path.write_text(
                json.dumps(
                    {
                        "feeds": [
                            {"time": "2026-03-25T03:00:00", "volume_oz": 3.5},
                            {"time": "2026-03-25T06:00:00", "volume_oz": 4.0},
                            {"time": "2026-03-26T01:00:00", "volume_oz": 3.0},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            points = validate_agent_forecast(
                forecast_path,
                latest_activity_time=datetime(2026, 3, 25, 0, 0, 0),
                horizon_hours=24,
            )

        self.assertEqual(len(points), 2)
        self.assertEqual(points[0].time, datetime(2026, 3, 25, 3, 0))
        self.assertEqual(points[1].time, datetime(2026, 3, 25, 6, 0))

    def test_validate_agent_forecast_rejects_all_beyond_horizon(self) -> None:
        """If every point is beyond the horizon, the forecast is rejected."""
        with tempfile.TemporaryDirectory(
            prefix="feedcast-agent-runner-test-"
        ) as temp_dir:
            forecast_path = Path(temp_dir) / "forecast.json"
            forecast_path.write_text(
                json.dumps(
                    {
                        "feeds": [
                            {"time": "2026-03-26T12:00:00", "volume_oz": 3.5},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(RuntimeError, "no feeds within"):
                validate_agent_forecast(
                    forecast_path,
                    latest_activity_time=datetime(2026, 3, 25, 0, 0, 0),
                    horizon_hours=24,
                )
