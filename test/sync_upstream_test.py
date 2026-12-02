import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "kele_sync_upstream",
    ROOT / "skills" / "kele" / "scripts" / "sync_upstream.py",
)
sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)

DISCOVER_SPEC = importlib.util.spec_from_file_location(
    "kele_discover",
    ROOT / "skills" / "kele" / "scripts" / "discover.py",
)
discover = importlib.util.module_from_spec(DISCOVER_SPEC)
DISCOVER_SPEC.loader.exec_module(discover)


class SyncUpstreamTest(unittest.TestCase):
    def test_skill_roots_match_discover_and_cli(self):
        home = Path("C:/Users/example")
        env = {"CLAUDE_CONFIG_DIR": "D:/claude"}
        self.assertEqual(sync.skill_roots(home, env), discover.skill_roots(home, env))
        cursor, claude, agents = sync.skill_roots(home, env)
        self.assertEqual(cursor, home / ".cursor" / "skills")
        self.assertEqual(claude, Path("D:/claude") / "skills")
        self.assertEqual(agents, home / ".agents" / "skills")
        fallback = sync.skill_roots(home, {"CLAUDE_CONFIG_DIR": "  "})
        self.assertEqual(fallback[1], home / ".claude" / "skills")

    def test_grill_me_is_not_an_install_target(self):
        self.assertIsNone(sync.parse_only("grill-me"))
        self.assertEqual(sync.parse_only("all"), {"mattpocock", "pstack"})
        source = (ROOT / "skills" / "kele" / "scripts" / "sync_upstream.py").read_text(encoding="utf-8")
        self.assertNotIn("GRILL_ME_URL", source)
        self.assertNotIn("grill-me", source)
        self.assertNotIn("会自动进入", source)

    def test_default_skills_match_the_installer(self):
        names = [name for _rel, name in sync.MATTOCOCK_SKILLS]
        self.assertEqual(names, ["grill-with-docs", "improve-codebase-architecture"])
        self.assertEqual(
            sync.PSTACK_CORE,
            (
                "poteto-mode",
                "architect",
                "interrogate",
                "create-verification-skill",
                "maintain-verification-skill",
                "tdd",
            ),
        )
        self.assertEqual(sync.GSTACK_SKILLS, ("guard",))
        self.assertNotIn("setup-pstack", sync.PSTACK_CORE)


if __name__ == "__main__":
    unittest.main()
