"""Parity and safety guardrail tests for free-up-storage and interactive-gate skill wiring."""

from __future__ import annotations

import pathlib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


class FreeUpStorageAndInteractiveGateTests(unittest.TestCase):
    def test_agents_md_enforces_universal_question_rule_for_all_skills(self) -> None:
        agents = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Universal Question Rule (All Tasks & Skills)", agents)
        self.assertIn("skills/interactive-gate/SKILL.md", agents)
        self.assertIn("structured question tool", agents)
        self.assertIn("Host Capabilities", agents)

    def test_free_up_storage_protects_lsps_models_and_key_dirs(self) -> None:
        skill = (REPO_ROOT / "skills" / "free-up-storage" / "SKILL.md").read_text(encoding="utf-8")
        taxonomy = (
            REPO_ROOT / "skills" / "free-up-storage" / "references" / "cleanup-taxonomy.md"
        ).read_text(encoding="utf-8")
        for token in (
            ".serena\\language_servers",
            ".ollama",
            ".dsh",
            ".android",
            ".cli-hub",
            ".cli-proxy-api",
            ".stacher",
            "interactive-gate",
            "WizTree",
        ):
            self.assertIn(token, skill, f"SKILL.md missing {token}")
            self.assertIn(token, taxonomy, f"cleanup-taxonomy.md missing {token}")
        self.assertIn("structured_question", skill)

    def test_scan_storage_ps1_is_ascii_no_bom_and_has_admin_block(self) -> None:
        ps1 = REPO_ROOT / "skills" / "free-up-storage" / "scripts" / "scan-storage.ps1"
        raw = ps1.read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), "UTF-8 BOM is forbidden")
        text = raw.decode("ascii")
        self.assertIn("AUTO-GENERATED ADMIN POWERSHELL BLOCK", text)
        self.assertIn("WizTreeCsv", text)
        self.assertIn("PROTECTED", text)
        for protected_dir in (".dsh", ".android", ".stacher", ".serena", ".ollama"):
            self.assertIn(protected_dir, text)
            self.assertIn(f"\\\\\\{protected_dir}\\\\", text)

    def test_interactive_skills_reference_ask_question(self) -> None:
        for name in (
            "code-audit",
            "ecosystem",
            "free-up-storage",
            "gemini-web",
            "handover",
            "interactive-gate",
            "power-profiles",
            "context-harvester",
            "repo-bootstrap",
            "repo-sync",
            "uiux-audit",
        ):
            txt = (REPO_ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("interactive-gate", txt, f"{name}/SKILL.md missing interactive-gate reference")
            self.assertNotIn("ask_question", txt, f"{name}/SKILL.md should route via interactive-gate instead of hardcoding ask_question")
        mo_txt = (REPO_ROOT / "plugins" / "obsidian-suite" / "skills" / "markdown-organizer" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("interactive-gate", mo_txt)
        self.assertNotIn("ask_question", mo_txt)


if __name__ == "__main__":
    unittest.main()
