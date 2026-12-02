import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "dune-init" / "scripts" / "check_comments.py"
MESSAGE = "禁止用注释解释临时补丁或提醒下一个 Agent"


def run_git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)


class CheckCommentsTest(unittest.TestCase):
    def test_flags_docstrings_isolated_strings_and_jsx(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            run_git(repo, "init")
            run_git(repo, "config", "user.email", "test@example.com")
            run_git(repo, "config", "user.name", "test")
            base = repo / "base.py"
            base.write_text("x = 1\n", encoding="utf-8")
            run_git(repo, "add", "base.py")
            run_git(repo, "commit", "-m", "base")
            base.write_text('x = 1\n\n"""added doc"""\n', encoding="utf-8")
            (repo / "strings.py").write_text(
                '"""module doc"""\n\n'
                "def run():\n"
                '    """function doc"""\n'
                '    """isolated"""\n'
                '    return "keep"\n\n'
                "class Box:\n"
                '    """class doc"""\n'
                '    value = "keep"\n',
                encoding="utf-8",
            )
            (repo / "clean.py").write_text(
                "def run():\n"
                '    message = "keep"\n'
                '    return "keep"\n',
                encoding="utf-8",
            )
            (repo / "coding.py").write_text("# -*- coding: utf-8 -*-\nvalue = 1\n", encoding="utf-8")
            (repo / "note.py").write_text("# temporary patch\nvalue = 1\n", encoding="utf-8")
            (repo / "view.tsx").write_text(
                "export function View() {\n"
                "  return (\n"
                "    <div>\n"
                "      {/*\n"
                "        hidden\n"
                "      */}\n"
                "      <span>{/* label */}</span>\n"
                "    </div>\n"
                "  );\n"
                "}\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPT)],
                cwd=repo,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            output = result.stdout
            self.assertIn(MESSAGE, output)
            self.assertIn("base.py:3:", output)
            self.assertIn("strings.py:1:", output)
            self.assertIn("strings.py:4:", output)
            self.assertIn("strings.py:5:", output)
            self.assertIn("strings.py:9:", output)
            self.assertIn("note.py:1:", output)
            self.assertIn("view.tsx:4:", output)
            self.assertIn("view.tsx:5:", output)
            self.assertIn("view.tsx:6:", output)
            self.assertIn("view.tsx:7:", output)
            self.assertNotIn("clean.py", output)
            self.assertNotIn("coding.py", output)
            self.assertNotIn("base.py:1:", output)
            self.assertNotIn('return "keep"', output)


if __name__ == "__main__":
    unittest.main()
