import json
import os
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


def init_repo(repo):
    run_git(repo, "init")
    run_git(repo, "config", "user.email", "test@example.com")
    run_git(repo, "config", "user.name", "test")


def run_script(repo, *args, payload=None, env=None):
    child_env = os.environ.copy()
    child_env.pop("CURSOR_PROJECT_DIR", None)
    child_env.pop("CLAUDE_PROJECT_DIR", None)
    if env:
        child_env.update(env)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=repo,
        input="" if payload is None else json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        env=child_env,
    )


def hook_payload(event, **extra):
    payload = {
        "hook_event_name": event,
        "conversation_id": "conv-1",
        "session_id": "conv-1",
        "status": "completed",
        "loop_count": 0,
    }
    payload.update(extra)
    return payload


def ag_payload(event, **extra):
    payload = {
        "hookEventName": event,
        "conversationId": "conv-ag",
        "rootConversationId": "conv-ag",
        "transcriptPath": "~/.gemini/antigravity-ide/brain/conv-ag/transcript.jsonl",
        "fullyIdle": True,
        "continuationActive": False,
        "executionNum": 0,
        "terminationReason": "NO_TOOL_CALL",
    }
    payload.update(extra)
    return payload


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

    def test_ignores_gitignored_files_and_committed_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            (repo / ".gitignore").write_text("*.log\n", encoding="utf-8")
            (repo / "kept.py").write_text("# already committed\nx = 1\n", encoding="utf-8")
            (repo / "note.log").write_text("# ignored\n", encoding="utf-8")
            run_git(repo, "add", ".gitignore", "kept.py")
            run_git(repo, "commit", "-m", "base")
            (repo / "kept.py").write_text("# already committed\nx = 2\n", encoding="utf-8")
            result = run_script(repo)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("kept.py", result.stdout)
            self.assertNotIn("note.log", result.stdout)

    def test_hook_does_not_repeat_existing_untracked_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            (repo / "draft.py").write_text("# draft outside gitignore\nx = 1\n", encoding="utf-8")
            started = run_script(repo, "--hook", "cursor", payload=hook_payload("sessionStart", composer_mode="agent"))
            self.assertEqual(started.returncode, 0, started.stderr)
            self.assertEqual(json.loads(started.stdout), {})
            first = run_script(repo, "--hook", "cursor", payload=hook_payload("stop"))
            self.assertEqual(json.loads(first.stdout), {}, first.stdout)
            again = run_script(repo, "--hook", "cursor", payload=hook_payload("stop", loop_count=1))
            self.assertEqual(json.loads(again.stdout), {})

    def test_hook_followup_once_for_new_comment(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            (repo / "base.py").write_text("x = 1\n", encoding="utf-8")
            run_git(repo, "add", "base.py")
            run_git(repo, "commit", "-m", "base")
            started = run_script(repo, "--hook", "cursor", payload=hook_payload("sessionStart"))
            self.assertEqual(json.loads(started.stdout), {})
            (repo / "base.py").write_text("x = 1  # added now\n", encoding="utf-8")
            (repo / "other.py").write_text("# untouched draft\n", encoding="utf-8")
            first = run_script(
                repo,
                "--hook",
                "cursor",
                payload=hook_payload("stop", modified_files=[str(repo / "base.py")]),
            )
            body = json.loads(first.stdout)
            self.assertIn(MESSAGE, body["followup_message"])
            self.assertIn("base.py:1:", body["followup_message"])
            self.assertNotIn("other.py", body["followup_message"])
            (repo / "other.py").unlink()
            second = run_script(repo, "--hook", "cursor", payload=hook_payload("stop", loop_count=0))
            self.assertEqual(json.loads(second.stdout), {}, second.stdout)
            third = run_script(repo, "--hook", "claude", payload=hook_payload("Stop", stop_hook_active=True))
            self.assertEqual(json.loads(third.stdout), {})

    def test_prompt_snapshot_then_only_new_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            (repo / "old.py").write_text("# old\n", encoding="utf-8")
            prompted = run_script(repo, "--hook", "cursor", payload=hook_payload("beforeSubmitPrompt", prompt="go"))
            self.assertEqual(json.loads(prompted.stdout), {})
            (repo / "new.py").write_text("# new\n", encoding="utf-8")
            stopped = run_script(repo, "--hook", "cursor", payload=hook_payload("stop"))
            body = json.loads(stopped.stdout)
            self.assertIn("new.py:1:", body["followup_message"])
            self.assertNotIn("old.py", body["followup_message"])

    def test_first_stop_without_snapshot_records_and_allows(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            (repo / "old.py").write_text("# old\n", encoding="utf-8")
            first = run_script(repo, "--hook", "gemini", payload=hook_payload("AfterAgent"))
            self.assertEqual(json.loads(first.stdout), {})
            (repo / "new.py").write_text("# new\n", encoding="utf-8")
            second = run_script(repo, "--hook", "gemini", payload=hook_payload("AfterAgent"))
            body = json.loads(second.stdout)
            self.assertEqual(body["decision"], "deny")
            self.assertIn("new.py:1:", body["reason"])
            self.assertNotIn("old.py", body["reason"])

    def test_pre_commit_ignores_untracked_and_unstaged(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            base = repo / "base.py"
            base.write_text("x = 1\n", encoding="utf-8")
            run_git(repo, "add", "base.py")
            run_git(repo, "commit", "-m", "base")
            (repo / "scratch.py").write_text("# draft\nx = 1\n", encoding="utf-8")
            base.write_text("x = 1  # later\n", encoding="utf-8")
            ignored = run_script(repo, "--pre-commit")
            self.assertEqual(ignored.returncode, 0, ignored.stdout + ignored.stderr)
            self.assertEqual(ignored.stdout, "")
            run_git(repo, "add", "base.py")
            staged = run_script(repo, "--pre-commit")
            self.assertEqual(staged.returncode, 1, staged.stdout)
            self.assertIn("base.py:1:", staged.stdout)
            self.assertNotIn("scratch.py", staged.stdout)

    def test_tracked_file_covered_by_gitignore_is_not_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            kept = repo / "kept.py"
            kept.write_text("x = 1\n", encoding="utf-8")
            run_git(repo, "add", "kept.py")
            run_git(repo, "commit", "-m", "base")
            (repo / ".gitignore").write_text("kept.py\n", encoding="utf-8")
            kept.write_text("x = 1  # later\n", encoding="utf-8")
            (repo / "note.log").write_text("# ignored\n", encoding="utf-8")
            (repo / ".gitignore").write_text("kept.py\n*.log\n", encoding="utf-8")
            result = run_script(repo)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("kept.py", result.stdout)
            self.assertNotIn("note.log", result.stdout)

    def test_existing_hook_command_stops_repeating_after_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            (repo / "draft.py").write_text("# draft outside gitignore\n", encoding="utf-8")
            env = {"CURSOR_PROJECT_DIR": str(repo)}
            first = run_script(repo, env=env)
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            self.assertEqual(first.stdout, "")
            second = run_script(repo, env=env)
            self.assertEqual(second.returncode, 0, second.stdout)
            (repo / "new.py").write_text("# new\n", encoding="utf-8")
            third = run_script(repo, env=env)
            self.assertEqual(third.returncode, 1, third.stdout)
            self.assertIn("new.py:1:", third.stdout)
            self.assertNotIn("draft.py", third.stdout)
            fourth = run_script(repo, env=env)
            self.assertEqual(fourth.returncode, 0, fourth.stdout)

    def test_antigravity_stop_continues_once_and_ignores_subagent_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            (repo / "old.py").write_text("# old\n", encoding="utf-8")
            prompted = run_script(repo, payload=ag_payload("PreInvocation"))
            self.assertEqual(json.loads(prompted.stdout), {})
            (repo / "new.py").write_text("# new\n", encoding="utf-8")
            busy = run_script(repo, payload=ag_payload("Stop", fullyIdle=False))
            self.assertEqual(json.loads(busy.stdout), {})
            canceled = run_script(repo, payload=ag_payload("Stop", terminationReason="USER_CANCELED"))
            self.assertEqual(json.loads(canceled.stdout), {})
            stopped = run_script(repo, payload=ag_payload("Stop"))
            body = json.loads(stopped.stdout)
            self.assertEqual(body["decision"], "continue")
            self.assertNotIn("followup_message", body)
            self.assertIn("new.py:1:", body["reason"])
            self.assertNotIn("old.py", body["reason"])
            again = run_script(repo, payload=ag_payload("Stop", continuationActive=True, executionNum=1))
            self.assertEqual(json.loads(again.stdout), {})
            (repo / "newer.py").write_text("# newer\n", encoding="utf-8")
            child = run_script(
                repo,
                "--hook",
                "antigravity",
                payload=ag_payload("Stop", conversationId="sub-1"),
            )
            child_body = json.loads(child.stdout)
            self.assertEqual(child_body["decision"], "continue")
            self.assertIn("newer.py:1:", child_body["reason"])
            self.assertNotIn("new.py", child_body["reason"])
            self.assertNotIn("old.py", child_body["reason"])

    def test_antigravity_fields_do_not_steal_claude_or_gemini(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            (repo / "old.py").write_text("# old\n", encoding="utf-8")
            started = run_script(repo, payload=hook_payload("sessionStart"))
            self.assertEqual(json.loads(started.stdout), {})
            (repo / "new.py").write_text("# new\n", encoding="utf-8")
            stopped = run_script(repo, payload=hook_payload("Stop"))
            body = json.loads(stopped.stdout)
            self.assertEqual(body["decision"], "block")
            self.assertIn("new.py:1:", body["reason"])
            recorded = run_script(repo, payload=hook_payload("AfterAgent", conversation_id="other", session_id="other"))
            self.assertEqual(json.loads(recorded.stdout), {})
            (repo / "third.py").write_text("# third\n", encoding="utf-8")
            gemini = run_script(repo, payload=hook_payload("AfterAgent", conversation_id="other", session_id="other"))
            gemini_body = json.loads(gemini.stdout)
            self.assertEqual(gemini_body["decision"], "deny")
            self.assertIn("third.py:1:", gemini_body["reason"])

    def test_hook_json_without_flag_uses_cursor_followup_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            (repo / "old.py").write_text("# old\n", encoding="utf-8")
            started = run_script(repo, payload=hook_payload("sessionStart", cursor_version="1.0"))
            self.assertEqual(json.loads(started.stdout), {})
            (repo / "new.py").write_text("# new\n", encoding="utf-8")
            stopped = run_script(repo, payload=hook_payload("stop", cursor_version="1.0"))
            body = json.loads(stopped.stdout)
            self.assertIn("new.py:1:", body["followup_message"])
            self.assertNotIn("old.py", body["followup_message"])
            again = run_script(repo, payload=hook_payload("stop", cursor_version="1.0"))
            self.assertEqual(json.loads(again.stdout), {})

    def test_ignores_js_regex_and_template_slashes_but_flags_real_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_repo(repo)
            (repo / "hooks.js").write_text(
                "const isHook = /\\.cursor\\/hooks\\//i;\n"
                "const apiRe = /https?:\\/\\/[a-z/]+\\/api\\//g;\n"
                "function check(p) {\n"
                "  return /\\.claude\\/hooks\\//.test(p);\n"
                "}\n"
                "const tpl = `prefix//suffix`;\n",
                encoding="utf-8",
            )
            (repo / "raw.go").write_text(
                "package main\n"
                "var pattern = `a//b`\n",
                encoding="utf-8",
            )
            (repo / "real_comments.js").write_text(
                "const ratio = a / b; // real trailing comment\n"
                "const re = /\\.cursor\\/hooks\\//i; // after regex\n"
                "const msg = `a//b`; // after template\n",
                encoding="utf-8",
            )
            result = run_script(repo)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            output = result.stdout
            self.assertNotIn("hooks.js", output)
            self.assertNotIn("raw.go", output)
            self.assertIn("real_comments.js:1:", output)
            self.assertIn("real_comments.js:2:", output)
            self.assertIn("real_comments.js:3:", output)


if __name__ == "__main__":
    unittest.main()
