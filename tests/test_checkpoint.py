"""Unit tests for scripts/checkpoint.py (stdlib unittest)."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
CHECKPOINT = REPO_ROOT / "scripts" / "checkpoint.py"


def _run_cp(args: list[str], stdin_obj: dict | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECKPOINT), *args],
        input=json.dumps(stdin_obj) if stdin_obj is not None else None,
        capture_output=True,
        text=True,
        check=False,
    )


def _init_git_repo(path: pathlib.Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=str(path), check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(path), check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=str(path), check=True)
    (path / "README.md").write_text("# Demo\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=str(path), check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=str(path), check=True)


class CheckpointTests(unittest.TestCase):
    def test_boot_outside_git_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = _run_cp(["boot", "--repo", tmp, "--json"])
            self.assertEqual(proc.returncode, 0)
            data = json.loads(proc.stdout)
            self.assertFalse(data["git"])

    def test_boot_skips_gitnexus_on_framework_repo(self) -> None:
        proc = _run_cp(["boot", "--repo", str(REPO_ROOT), "--json"])
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        joined = "\n".join(data.get("lines") or [])
        self.assertNotIn("GitNexus", joined)
        self.assertNotIn("Serena", joined)

    def test_track_finish_and_forbidden_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            _init_git_repo(repo)
            (repo / "TEMP_NOTES_demo.md").write_text("scratch\n", encoding="utf-8")
            t_proc = _run_cp(["track", "--repo", str(repo), "TEMP_NOTES_demo.md"])
            self.assertEqual(t_proc.returncode, 0)

            f_proc = _run_cp(["finish", "--repo", str(repo), "--json"])
            self.assertEqual(f_proc.returncode, 0)
            data = json.loads(f_proc.stdout)
            self.assertTrue(data["actionable"])
            self.assertIn("Forbidden/disposable", "\n".join(data["lines"]))

            ack_proc = _run_cp(["finish", "--repo", str(repo), "--ack", "--json"])
            self.assertEqual(ack_proc.returncode, 0)
            dirty_file = repo / ".git" / "agent-checkpoint" / "dirty.txt"
            self.assertFalse(dirty_file.exists())

    def test_antigravity_hook_protocol_schemas(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            _init_git_repo(repo)
            # SessionStart
            b_proc = _run_cp(["boot", "--hook-protocol", "antigravity"], {"cwd": str(repo)})
            self.assertEqual(b_proc.returncode, 0)
            b_json = json.loads(b_proc.stdout)
            self.assertIn("injectSteps", b_json)

            # PostToolUse
            t_proc = _run_cp(
                ["track", "--hook-protocol", "antigravity"],
                {"cwd": str(repo), "toolCall": {"name": "write_file", "args": {"Path": str(repo / "app.py")}}},
            )
            self.assertEqual(t_proc.returncode, 0)
            self.assertEqual(json.loads(t_proc.stdout), {})

            # Stop with continuationActive=True must always stop (no loop)
            s_proc = _run_cp(
                ["finish", "--hook-protocol", "antigravity"],
                {"cwd": str(repo), "continuationActive": True, "terminationReason": "NO_TOOL_CALL"},
            )
            self.assertEqual(s_proc.returncode, 0)
            self.assertEqual(json.loads(s_proc.stdout)["decision"], "stop")


if __name__ == "__main__":
    unittest.main()
