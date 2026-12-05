"""Unit tests for targeted Windows Defender scanner & persistence auditor."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "skills" / "targeted-av-scan" / "scripts"))
import targeted_av_scan as av  # noqa: E402


class TargetedAvScanTests(unittest.TestCase):
    def test_collect_targets_filters_non_executables_and_large_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "game.pak").write_bytes(b"0" * 100)
            (root / "movie.mkv").write_bytes(b"0" * 100)
            (root / "setup.exe").write_bytes(b"MZ" * 10)
            (root / "patch.zip").write_bytes(b"PK" * 10)
            (root / "huge.exe").write_bytes(b"0" * 2048)

            res = av.collect_targets([root], av.DEFAULT_EXEC_EXTS, max_file_bytes=1024)
            names = [pathlib.Path(t["path"]).name for t in res["targets"]]
            self.assertEqual(names, ["setup.exe"])
            self.assertEqual([pathlib.Path(s["path"]).name for s in res["skipped_large"]], ["huge.exe"])

            with_arch = av.collect_targets(
                [root], av.DEFAULT_EXEC_EXTS | av.ARCHIVE_EXTS, max_file_bytes=1024
            )
            arch_names = sorted(pathlib.Path(t["path"]).name for t in with_arch["targets"])
            self.assertEqual(arch_names, ["patch.zip", "setup.exe"])

    def test_deduplicate_paths_drops_nested_children(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = pathlib.Path(tmp)
            child = parent / "sub"
            child.mkdir()
            deduped = av.deduplicate_paths([child, parent, parent])
            self.assertEqual(deduped, [parent.resolve()])

    def test_run_scan_distinguishes_clean_threat_and_lock_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            root = base / "targets"
            root.mkdir()
            (root / "ok.exe").write_bytes(b"1")
            (root / "bad.dll").write_bytes(b"2")
            (root / "locked.ps1").write_bytes(b"3")
            fake_mp = base / "MpCmdRun.exe"
            fake_mp.write_bytes(b"0")

            def fake_runner(cmd: list[str], timeout: float) -> tuple[int, str, str]:
                target = cmd[-1]
                if target.endswith("ok.exe"):
                    return 0, "found no threats.", ""
                if target.endswith("bad.dll"):
                    return 2, "found threats: Trojan:Win32/Test", ""
                return -2, "", "Timed out"

            res = av.run_scan(
                [root],
                runner=fake_runner,
                mpcmdrun_path=fake_mp,
                as_json=True,
            )
            self.assertEqual(res["clean_count"], 1)
            self.assertEqual(len(res["threats"]), 1)
            self.assertEqual(len(res["errors"]), 1)
            self.assertTrue(res["threats"][0]["path"].endswith("bad.dll"))

    def test_audit_flags_hidden_webcache_task(self) -> None:
        payload = """
        {
          "is_admin": false,
          "tasks": [
            {
              "TaskPath": "\\\\",
              "TaskName": "dllhost",
              "State": "Ready",
              "Hidden": true,
              "Action": "C:\\\\Windows\\\\system32\\\\cmd.exe /c C:\\\\Users\\\\u\\\\AppData\\\\Local\\\\Microsoft\\\\Windows\\\\WebCache\\\\M\\\\build.cmd"
            },
            {
              "TaskPath": "\\\\",
              "TaskName": "StartCN",
              "State": "Ready",
              "Hidden": false,
              "Action": "\\"C:\\\\Program Files\\\\AMD\\\\CNext\\\\CNext\\\\cncmd.exe\\" startwithdelay"
            },
            {
              "TaskPath": "\\\\",
              "TaskName": "LibreHardwareMonitor",
              "State": "Running",
              "Hidden": false,
              "Action": "C:\\\\Users\\\\u\\\\AppData\\\\Local\\\\Programs\\\\LibreHardwareMonitor\\\\LibreHardwareMonitor.exe"
            }
          ],
          "run_entries": [],
          "exclusions": null
        }
        """

        def fake_runner(cmd: list[str], timeout: float) -> tuple[int, str, str]:
            return 0, payload, ""

        audit = av.audit_persistence(fake_runner)
        self.assertEqual(audit["exclusions"], "requires_admin")
        self.assertEqual(len(audit["flagged_tasks"]), 1)
        self.assertEqual(audit["flagged_tasks"][0]["TaskName"], "dllhost")

    def test_default_scan_roots_reads_env_and_registry(self) -> None:
        import json
        import os
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            reg_dir = base / "from_registry"
            env_dir = base / "from_env"
            reg_dir.mkdir()
            env_dir.mkdir()
            reg_file = base / "ecosystem-registry.json"
            reg_file.write_text(json.dumps({"paths": {"avScanExtraRoots": [str(reg_dir)]}}), encoding="utf-8")

            with mock.patch.dict(
                os.environ,
                {
                    "TARGETED_AV_EXTRA_ROOTS": str(env_dir),
                    "TEMP": str(base / "no_temp"),
                    "LOCALAPPDATA": str(base / "no_localappdata"),
                },
            ):
                roots = av.default_scan_roots(registry_path=reg_file)
            self.assertIn(reg_dir.resolve(), roots)
            self.assertIn(env_dir.resolve(), roots)


if __name__ == "__main__":
    unittest.main()
