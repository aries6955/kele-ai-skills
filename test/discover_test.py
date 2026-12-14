import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "kele_discover_under_test",
    ROOT / "skills" / "kele" / "scripts" / "discover.py",
)
discover = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(discover)


class DiscoverTest(unittest.TestCase):
    def test_weak_markers_stay_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "proj"
            (root / "src").mkdir(parents=True)
            (root / "test").mkdir()
            (root / "README.md").write_text("hello\n", encoding="utf-8")
            (root / ".gitignore").write_text(".env\n", encoding="utf-8")
            (root / "src" / "main.py").write_text("print(1)\n", encoding="utf-8")
            home = Path(tmp) / "home"
            home.mkdir()
            payload = discover.scan(root, home, {})
            self.assertEqual(payload["project"], "老项目")
            self.assertEqual(payload["modules"]["安全配置"], "已有（待核对）")
            self.assertEqual(payload["modules"]["测试/验证"], "已有（待核对）")

    def test_real_security_and_tests_count_as_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "proj"
            (root / "tests").mkdir(parents=True)
            (root / "security.md").write_text("secrets stay out of git\n", encoding="utf-8")
            (root / "tests" / "test_app.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
            payload = discover.scan(root, Path(tmp) / "home", {})
            self.assertEqual(payload["modules"]["安全配置"], "已有")
            self.assertEqual(payload["modules"]["测试/验证"], "已有")

    def test_guard_is_a_skill_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            guard = home / ".agents" / "skills" / "guard"
            guard.mkdir(parents=True)
            (guard / "SKILL.md").write_text("---\nname: guard\n---\n", encoding="utf-8")
            decoy = home / ".cursor" / "skills" / "gstack"
            decoy.mkdir(parents=True)
            (decoy / "setup").write_text("nope", encoding="utf-8")
            skipped = home / ".cursor" / "skills" / "setup-pstack"
            skipped.mkdir(parents=True)
            (skipped / "SKILL.md").write_text("---\nname: setup-pstack\n---\n", encoding="utf-8")
            claude = Path(tmp) / "claude"
            docs = claude / "skills" / "grill-with-docs"
            docs.mkdir(parents=True)
            (docs / "SKILL.md").write_text("---\nname: grill-with-docs\n---\n", encoding="utf-8")
            found = discover.find_upstream(home, {"CLAUDE_CONFIG_DIR": str(claude)})
            self.assertNotIn("grill-me", found)
            self.assertNotIn("gstack", found)
            self.assertTrue(str(found["guard"]["cursor"]).endswith("guard"))
            self.assertIsNone(found["guard"]["claude"])
            self.assertTrue(str(found["grill-with-docs"]["claude"]).endswith("grill-with-docs"))
            self.assertNotIn("setup-pstack", found["pstack"]["map"]["cursor"])

    def test_cli_prints_module_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "proj"
            root.mkdir()
            (root / "README.md").write_text("hello\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "skills" / "kele" / "scripts" / "discover.py"), str(root)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["project"], "空项目")
            self.assertIn("guard", payload["upstream"])
            self.assertNotIn("grill-me", payload["upstream"])
            self.assertEqual(payload["ai_rules"], [])
            self.assertEqual(payload["hooks"], [])

    def test_detects_ai_rule_files_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "proj"
            expected = [
                ".agent/rules/core.md",
                ".claude/rules/api.md",
                ".clinerules/base.md",
                ".cursor/rules/arch.mdc",
                ".cursor/rules/notes.md",
                ".cursorrules",
                ".github/copilot-instructions.md",
                ".github/instructions/backend.md",
                ".windsurf/rules/style.md",
                ".windsurfrules",
                "AGENTS.md",
                "CLAUDE.md",
                "GEMINI.md",
                "packages/api/CLAUDE.md",
            ]
            ignored = [
                "README.md",
                "SECURITY.md",
                "docs/specs/app.md",
                "docs/adr/001.md",
                ".github/PULL_REQUEST_TEMPLATE.md",
                ".cursor/hooks.json",
            ]
            for rel in expected + ignored:
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("content\n", encoding="utf-8")
            payload = discover.scan(root, Path(tmp) / "home", {})
            self.assertEqual(payload["ai_rules"], sorted(expected))

    def test_detects_hook_configs_with_real_hooks_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "proj"
            files = {
                ".agents/hooks.json": '{"dune-comments": {"Stop": [{"command": "python check_comments.py"}]}}\n',
                ".cursor/hooks.json": '{"version": 1, "hooks": {}}\n',
                ".codex/hooks.json": '{"hooks": {}}\n',
                ".windsurf/hooks.json": '{"hooks": {}}\n',
                ".github/hooks/guard.json": '{"version": 1, "hooks": {}}\n',
                ".claude/settings.json": '{"hooks": {"Stop": [{"command": "node check.mjs"}]}}\n',
                ".claude/settings.local.json": '{"permissions": {"allow": []}}\n',
                ".gemini/settings.json": '{"hooks": {}}\n',
                ".github/workflows/ci.yml": "name: ci\n",
            }
            for rel, content in files.items():
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            payload = discover.scan(root, Path(tmp) / "home", {})
            self.assertEqual(
                payload["hooks"],
                [
                    ".agents/hooks.json",
                    ".claude/settings.json",
                    ".codex/hooks.json",
                    ".cursor/hooks.json",
                    ".github/hooks/guard.json",
                    ".windsurf/hooks.json",
                ],
            )


if __name__ == "__main__":
    unittest.main()
