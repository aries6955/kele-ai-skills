import importlib.util
import tempfile
import unittest
import urllib.error
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "kele_sync_upstream",
    ROOT / "skills" / "kele" / "scripts" / "sync_upstream.py",
)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

GITHUB = """---
name: grill-me
description: "from github"
---
# grill-me
github body
"""

PACKAGE = """---
name: grill-me
description: "from package"
disable-model-invocation: true
---
# grill-me
package body
"""


class Response:
    def __init__(self, payload, status=200):
        self.status = status
        self._payload = payload

    def read(self):
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def opener_for(payload, status=200):
    def opener(request, timeout):
        assert "kuidream/kele-ai-skills" in request.full_url
        assert request.full_url.endswith("/skills/grill-me/SKILL.md")
        assert timeout == 10
        return Response(payload, status)

    return opener


class SyncUpstreamTest(unittest.TestCase):
    def test_github_success_does_not_read_package(self):
        def packaged():
            raise AssertionError("拉取成功后不应读安装包")

        text, source = mod.resolve_grill_me_text(opener_for(GITHUB.encode()), packaged)
        self.assertEqual(source, "github")
        self.assertEqual(text, mod.normalize_grill_me(GITHUB))
        self.assertNotIn("disable-model-invocation", text)

    def test_bake_keeps_github_text_and_disables_standalone(self):
        repo_before = (ROOT / "skills" / "kele" / "scripts" / "grill-me-skill.md").read_bytes()

        def packaged():
            raise AssertionError("拉取成功后不应读安装包")

        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            kele = home / ".cursor" / "skills" / "kele"
            (kele / "scripts").mkdir(parents=True)
            (kele / "SKILL.md").write_text("---\nname: kele\n---\n", encoding="utf-8")
            (kele / "scripts" / "grill-me-skill.md").write_text("stale package\n", encoding="utf-8")
            standalone = home / ".claude" / "skills" / "grill-me" / "SKILL.md"
            standalone.parent.mkdir(parents=True)
            standalone.write_text(
                "---\nname: grill-me\ndescription: \"old auto\"\n---\n# grill-me\nold\n",
                encoding="utf-8",
            )
            self.assertTrue(mod.install_grill_me(home, opener_for(GITHUB.encode()), packaged))
            baked = (kele / "scripts" / "grill-me-skill.md").read_text(encoding="utf-8")
            self.assertEqual(baked, mod.normalize_grill_me(GITHUB))
            self.assertNotIn("stale package", baked)
            retired = standalone.read_text(encoding="utf-8")
            self.assertIn("disable-model-invocation: true", retired)
            self.assertIn("github body", retired)
            self.assertNotIn("old auto", retired)
            self.assertFalse((home / ".cursor" / "skills" / "grill-me").exists())
            self.assertFalse((home / ".agents" / "skills" / "grill-me").exists())
        self.assertEqual((ROOT / "skills" / "kele" / "scripts" / "grill-me-skill.md").read_bytes(), repo_before)

    def test_fetch_failure_uses_package_without_creating_standalone(self):
        def opener(request, timeout):
            raise urllib.error.URLError("offline")

        def packaged():
            return mod.normalize_grill_me(PACKAGE)

        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            kele = home / ".agents" / "skills" / "kele"
            (kele / "scripts").mkdir(parents=True)
            (kele / "SKILL.md").write_text("---\nname: kele\n---\n", encoding="utf-8")
            (kele / "scripts" / "grill-me-skill.md").write_text("github stale\n", encoding="utf-8")
            self.assertTrue(mod.install_grill_me(home, opener, packaged))
            baked = (kele / "scripts" / "grill-me-skill.md").read_text(encoding="utf-8")
            self.assertEqual(baked, mod.normalize_grill_me(PACKAGE))
            self.assertNotIn("github stale", baked)
            self.assertFalse((home / ".cursor" / "skills" / "grill-me").exists())

    def test_http_error_and_invalid_body_fall_back(self):
        def packaged():
            return mod.normalize_grill_me(PACKAGE)

        text, source = mod.resolve_grill_me_text(opener_for(b"not found", 404), packaged)
        self.assertEqual(source, "package")
        self.assertEqual(text, mod.normalize_grill_me(PACKAGE))
        text, source = mod.resolve_grill_me_text(opener_for(b"<html>nope</html>", 200), packaged)
        self.assertEqual(source, "package")
        self.assertIn("package body", text)

    def test_disable_flag_is_idempotent(self):
        once = mod.disable_model_invocation(GITHUB)
        self.assertIn("disable-model-invocation: true", once)
        self.assertIn("github body", once)
        self.assertEqual(mod.disable_model_invocation(once), once)
        self.assertEqual(mod.disable_model_invocation(PACKAGE), mod.normalize_grill_me(PACKAGE))

    def test_repo_copy_disables_auto_trigger(self):
        text = mod.local_grill_me_text()
        self.assertIsNotNone(text)
        self.assertIn("disable-model-invocation: true", text)
        self.assertIn("没有在执行 kele", text)
        self.assertIn("按 grill-me 追问", text)
        source = (ROOT / "skills" / "kele" / "scripts" / "sync_upstream.py").read_text(encoding="utf-8")
        self.assertNotIn("会自动进入", source)
        self.assertNotIn("不能关闭自动触发", source)
        self.assertEqual(
            mod.GRILL_ME_URL,
            "https://raw.githubusercontent.com/kuidream/kele-ai-skills/main/skills/grill-me/SKILL.md",
        )


if __name__ == "__main__":
    unittest.main()
