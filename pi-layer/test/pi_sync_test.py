"""Pi 适配自检：上游技能同步与探测都覆盖 ~/.pi/agent/skills。"""

import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sync = _load("kele_sync_upstream", "skills/kele/scripts/sync_upstream.py")
discover = _load("kele_discover", "skills/kele/scripts/discover.py")


class PiSkillRootTest(unittest.TestCase):
    def test_pi_root_appended_only_when_requested(self):
        home = Path("C:/Users/example")
        env = {}
        base = sync.skill_roots(home, env)
        self.assertEqual(len(base), 3)
        with_pi = sync.skill_roots(home, env, include_pi=True)
        self.assertEqual(with_pi[-1], home / ".pi" / "agent" / "skills")
        self.assertEqual(with_pi[:3], base)

    def test_default_roots_stay_in_sync_with_discover(self):
        home = Path("C:/Users/example")
        self.assertEqual(sync.skill_roots(home, {}), discover.skill_roots(home, {}))

    def test_find_upstream_reports_pi_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            skill = home / ".pi" / "agent" / "skills" / "grill-with-docs"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: grill-with-docs\n---\n", encoding="utf-8")
            found = discover.find_upstream(home, {})
            self.assertEqual(found["grill-with-docs"]["pi"], str(skill))
            self.assertIsNone(found["grill-with-docs"]["cursor"])
            self.assertIsNone(found["grill-with-docs"]["claude"])


if __name__ == "__main__":
    unittest.main()
