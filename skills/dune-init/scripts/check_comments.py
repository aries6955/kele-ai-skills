#!/usr/bin/env python3
"""检查新增注释。

不带参数时看 git diff 的新增行和未跟踪源文件。
--pre-commit 只看暂存区。
--hook 只追问本轮新出现的命中，同一条只发一次。
"""

from __future__ import annotations

import ast
import json
import os
import select
import subprocess
import sys
import threading
from collections import Counter
from pathlib import Path


MESSAGE = "禁止用注释解释临时补丁或提醒下一个 Agent，请通过命名、类型或测试表达意图并直接修复根因。"

HASH_EXT = {".php", ".py", ".rb", ".sh"}
SLASH_EXT = {
    ".c",
    ".cc",
    ".cjs",
    ".cpp",
    ".cs",
    ".go",
    ".h",
    ".hpp",
    ".java",
    ".js",
    ".jsx",
    ".kt",
    ".kts",
    ".mjs",
    ".rs",
    ".swift",
    ".ts",
    ".tsx",
}
JSX_EXT = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"}
SOURCE_EXT = HASH_EXT | SLASH_EXT
SKIP_PARTS = {"node_modules", "__pycache__", "dist", "build", "vendor", ".git"}


def main() -> int:
    args = sys.argv[1:]
    if "--hook" in args:
        index = args.index("--hook")
        agent = args[index + 1] if index + 1 < len(args) else ""
        return hook_main(agent)
    if "--pre-commit" in args:
        return report_cli(staged_only=True)
    payload = parse_hook_payload(read_available_stdin())
    if payload is not None:
        return hook_main_payload(detect_agent(payload), payload)
    if legacy_hook_env():
        return legacy_hook_main()
    return report_cli(staged_only=False)


def report_cli(staged_only: bool) -> int:
    try:
        hits = collect_hits(staged_only=staged_only)
    except OSError:
        return 0
    if not hits:
        return 0
    sys.stdout.write(format_hits(hits) + "\n")
    return 1


def collect_hits(staged_only: bool = False) -> list[tuple[str, int, str]]:
    if not inside_repo():
        return []
    hits: list[tuple[str, int, str]] = []
    seen: set[tuple[str, int, str]] = set()
    added: dict[str, set[int]] = {}
    diffs = [("diff", "--cached", "--unified=0", "--no-color")]
    if not staged_only:
        diffs.insert(0, ("diff", "--unified=0", "--no-color"))
    for diff_args in diffs:
        text = git_text(*diff_args)
        if text is None:
            continue
        for path, line_no, line in parse_diff(text):
            record(hits, seen, path, line_no, line)
            added.setdefault(path, set()).add(line_no)
    if not staged_only:
        for path in untracked():
            file_path = Path(path)
            if file_path.suffix.lower() not in SOURCE_EXT or skipped(path):
                continue
            try:
                lines = file_path.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            for line_no, line in enumerate(lines, start=1):
                record(hits, seen, path, line_no, line)
                added.setdefault(path, set()).add(line_no)
    for path, line_nos in added.items():
        flag_semantic(hits, seen, path, line_nos)
    return drop_ignored(hits)


def format_hits(hits: list[tuple[str, int, str]]) -> str:
    return "\n".join(f"{path}:{line_no}: {MESSAGE}" for path, line_no, _line in hits)


def add_hit(hits: list[tuple[str, int, str]], seen: set[tuple[str, int, str]], path: str, line_no: int, line: str) -> None:
    key = (path, line_no, line)
    if key in seen:
        return
    seen.add(key)
    hits.append(key)


def record(hits: list[tuple[str, int, str]], seen: set[tuple[str, int, str]], path: str, line_no: int, line: str) -> None:
    if skipped(path) or not deletable(line, Path(path).suffix.lower()):
        return
    add_hit(hits, seen, path, line_no, line)


def flag_semantic(hits: list[tuple[str, int, str]], seen: set[tuple[str, int, str]], path: str, line_nos: set[int]) -> None:
    if skipped(path) or not line_nos:
        return
    ext = Path(path).suffix.lower()
    if ext != ".py" and ext not in JSX_EXT:
        return
    try:
        source = Path(path).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return
    marked = python_marked_lines(source) if ext == ".py" else jsx_marked_lines(source)
    lines = source.splitlines()
    for line_no in sorted(marked & set(line_nos)):
        text = lines[line_no - 1] if 1 <= line_no <= len(lines) else ""
        add_hit(hits, seen, path, line_no, text)


def python_marked_lines(source: str) -> set[int]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    marked: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Expr):
            continue
        value = getattr(node, "value", None)
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            end = getattr(node, "end_lineno", None) or node.lineno
            marked.update(range(node.lineno, end + 1))
    return marked


def jsx_marked_lines(source: str) -> set[int]:
    marked: set[int] = set()
    in_block = False
    for lineno, line in enumerate(source.splitlines(), 1):
        if in_block:
            marked.add(lineno)
            if "*/}" in line or "*/" in line:
                in_block = False
            continue
        start = line.find("{/*")
        if start < 0:
            continue
        marked.add(lineno)
        if "*/" not in line[start + 3 :]:
            in_block = True
    return marked


def deletable(line: str, ext: str) -> bool:
    if ext not in SOURCE_EXT:
        return False
    stripped = line.strip()
    if not stripped or stripped.startswith("#!"):
        return False
    if ext == ".py" and stripped.startswith("#") and ("coding" in stripped or "-*-" in stripped):
        return False
    if ext == ".go" and stripped.startswith(("//go:", "//+build", "//export", "//line")):
        return False
    if ext in {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"} and stripped.startswith("///") and "<reference" in stripped:
        return False
    if ext in HASH_EXT and stripped.startswith("#"):
        return True
    if ext in SLASH_EXT and (
        stripped.startswith("//")
        or stripped.startswith("/*")
        or stripped.startswith("*/")
        or stripped.startswith("* ")
        or stripped == "*"
    ):
        return True
    return trailing_comment(line, ext)


REGEX_PREV_CHARS = set("([{,;:!=?&|^~+-*%<>")
REGEX_PREV_KEYWORDS = {
    "return",
    "case",
    "throw",
    "in",
    "of",
    "typeof",
    "void",
    "delete",
    "new",
    "yield",
    "await",
    "else",
    "do",
}


def trailing_comment(line: str, ext: str) -> bool:
    if ext in SLASH_EXT:
        is_js = ext in JSX_EXT
        index = outside_quotes(
            line,
            "//",
            allow_backtick=is_js or ext == ".go",
            backtick_escapes=is_js,
            allow_regex=is_js,
        )
        if index > 0 and "://" not in line[max(0, index - 8) : index + 3]:
            return bool(line[index + 2 :].strip())
    if ext in HASH_EXT:
        index = outside_quotes(line, "#")
        if index > 0 and line[index - 1].isspace():
            return bool(line[index + 1 :].strip())
    return False


def can_start_regex(line: str, index: int) -> bool:
    # 依据前一个非空字符或关键字区分 JS/TS 正则字面量与除法运算符
    pos = index - 1
    while pos >= 0 and line[pos].isspace():
        pos -= 1
    if pos < 0:
        return True
    ch = line[pos]
    if ch in REGEX_PREV_CHARS:
        return True
    if ch.isalnum() or ch in {"_", "$"}:
        end = pos + 1
        while pos >= 0 and (line[pos].isalnum() or line[pos] in {"_", "$"}):
            pos -= 1
        return line[pos + 1 : end] in REGEX_PREV_KEYWORDS
    return False


def consume_regex(line: str, start: int) -> int:
    # 扫描正则字面量 /.../，跳过转义序列与字符类 [...] 内的 /，避免 \/ 与闭合 / 拼出 // 被误判
    index = start + 1
    in_class = False
    while index < len(line):
        char = line[index]
        if char == "\\":
            index += 2
            continue
        if char == "[" and not in_class:
            in_class = True
            index += 1
            continue
        if char == "]" and in_class:
            in_class = False
            index += 1
            continue
        if char == "/" and not in_class:
            return index + 1
        index += 1
    return len(line)


def outside_quotes(
    line: str,
    token: str,
    *,
    allow_backtick: bool = False,
    backtick_escapes: bool = False,
    allow_regex: bool = False,
) -> int:
    quotes = {"'", '"', "`"} if allow_backtick else {"'", '"'}
    quote = ""
    escaped = False
    index = 0
    while index < len(line):
        char = line[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\" and (quote != "`" or backtick_escapes):
                escaped = True
            elif char == quote:
                quote = ""
            index += 1
            continue
        if char in quotes:
            quote = char
            index += 1
            continue
        if line.startswith(token, index):
            return index
        if (
            allow_regex
            and char == "/"
            and index + 1 < len(line)
            and line[index + 1] not in {"/", "*"}
            and can_start_regex(line, index)
        ):
            index = consume_regex(line, index)
            continue
        index += 1
    return -1


def parse_diff(text: str) -> list[tuple[str, int, str]]:
    path = None
    new_line = 0
    rows: list[tuple[str, int, str]] = []
    for raw in text.splitlines():
        if raw.startswith("diff --git "):
            path = None
            continue
        if raw.startswith("+++ "):
            name = raw[4:]
            path = None if name == "/dev/null" else name.removeprefix("b/")
            continue
        if raw.startswith("@@"):
            parts = raw.split()
            if len(parts) < 3 or not parts[2].startswith("+"):
                path = None
                continue
            new_line = int(parts[2][1:].split(",", 1)[0])
            continue
        if path is None:
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            rows.append((path, new_line, raw[1:]))
            new_line += 1
            continue
        if raw.startswith("-") or raw.startswith("\\"):
            continue
        new_line += 1
    return rows


def untracked() -> list[str]:
    text = git_text("ls-files", "--others", "--exclude-standard")
    if not text:
        return []
    return [line for line in text.splitlines() if line.strip()]


def skipped(path: str) -> bool:
    parts = path.replace("\\", "/").split("/")
    return any(part in SKIP_PARTS for part in parts)


HOOKS = {"cursor", "claude", "codex", "copilot", "gemini", "antigravity"}
START_EVENTS = {"sessionstart", "session_start"}
PROMPT_EVENTS = {"beforesubmitprompt", "userpromptsubmit", "preinvocation"}
STOP_EVENTS = {"stop", "subagentstop", "afteragent", "agentstop"}
HIT_LIMIT = 50


LEGACY_HOOK_ID = "legacy-hook"


def hook_main(agent: str) -> int:
    if agent not in HOOKS:
        return emit({})
    return hook_main_payload(agent, read_payload())


def hook_main_payload(agent: str, payload: dict | None) -> int:
    if agent not in HOOKS or payload is None:
        return emit({})
    try:
        return dispatch_hook(agent, payload)
    except (OSError, json.JSONDecodeError, ValueError):
        return emit({})


def legacy_hook_main() -> int:
    payload = {"conversation_id": LEGACY_HOOK_ID, "status": "completed", "loop_count": 0}
    try:
        state = load_state()
        if not same_conversation(state, payload):
            snapshot(payload)
            return 0
        current = collect_hits()
        fresh = newer(current, counter_from(state.get("hits")))
        pending = newer(fresh, counter_from(state.get("reported")))
        if not pending:
            return 0
        state["reported"] = list(state.get("reported") or []) + pairs(pending)
        save_state(state)
        sys.stdout.write(format_hits(pending[:HIT_LIMIT]) + extra_count(pending) + "\n")
        return 1
    except (OSError, json.JSONDecodeError, ValueError):
        return 0


def legacy_hook_env() -> bool:
    if sys.stdin.isatty():
        return False
    return bool(os.environ.get("CURSOR_PROJECT_DIR") or os.environ.get("CLAUDE_PROJECT_DIR"))


def detect_agent(payload: dict) -> str:
    if payload.get("cursor_version") or payload.get("workspace_roots"):
        return "cursor"
    if is_antigravity(payload):
        return "antigravity"
    event = str(payload.get("hook_event_name") or payload.get("hookEventName") or "").lower()
    if event == "afteragent":
        return "gemini"
    return "claude"


def is_antigravity(payload: dict) -> bool:
    if any(key in payload for key in ("continuationActive", "executionNum", "fullyIdle")):
        return True
    blob = " ".join(str(payload.get(key) or "") for key in ("transcriptPath", "artifactDirectoryPath")).lower()
    return "antigravity" in blob


def parse_hook_payload(raw: str) -> dict | None:
    if not raw or not raw.lstrip().startswith("{"):
        return None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    markers = (
        "hook_event_name",
        "hookEventName",
        "loop_count",
        "stop_hook_active",
        "composer_mode",
        "cursor_version",
        "continuationActive",
        "executionNum",
        "fullyIdle",
    )
    if not any(key in data for key in markers):
        return None
    return data


def read_available_stdin() -> str:
    if sys.stdin.isatty():
        return ""
    try:
        fd = sys.stdin.fileno()
    except (AttributeError, OSError, ValueError):
        return ""
    return read_fd(fd).decode("utf-8", "replace")


def read_fd(fd: int) -> bytes:
    try:
        ready, _, _ = select.select([fd], [], [], 0.25)
    except (ValueError, OSError):
        return read_fd_thread(fd)
    if not ready:
        return b""
    chunks: list[bytes] = []
    try:
        os.set_blocking(fd, False)
    except (AttributeError, OSError):
        return os.read(fd, 1024 * 1024)
    while True:
        try:
            piece = os.read(fd, 65536)
        except BlockingIOError:
            break
        if not piece:
            break
        chunks.append(piece)
    return b"".join(chunks)


def read_fd_thread(fd: int) -> bytes:
    box: list[bytes] = []

    def worker() -> None:
        try:
            box.append(os.read(fd, 1024 * 1024))
        except OSError:
            box.append(b"")

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    thread.join(0.25)
    if not box:
        return b""
    return box[0]


def drop_ignored(hits: list[tuple[str, int, str]]) -> list[tuple[str, int, str]]:
    ignored = ignored_paths(sorted({path for path, _line_no, _line in hits}))
    if not ignored:
        return hits
    return [hit for hit in hits if hit[0] not in ignored]


def ignored_paths(paths: list[str]) -> set[str]:
    if not paths:
        return set()
    # 使用 -z 与字节流交互，避免 Windows 下 text 模式写入 \r\n 导致 git check-ignore 失配，同时兼容特殊字符路径
    try:
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "-z", "--stdin"],
            input=("\0".join(paths) + "\0").encode("utf-8"),
            capture_output=True,
            check=False,
        )
    except OSError:
        return set()
    if result.returncode not in (0, 1):
        return set()
    decoded = result.stdout.decode("utf-8", errors="replace")
    return {item for item in decoded.split("\0") if item}


def dispatch_hook(agent: str, payload: dict) -> int:
    name = str(payload.get("hook_event_name") or payload.get("hookEventName") or "").lower()
    if name in START_EVENTS or (not name and "composer_mode" in payload and "status" not in payload):
        snapshot(payload)
        return emit({})
    if name in PROMPT_EVENTS or (not name and "prompt" in payload and "status" not in payload and "loop_count" not in payload):
        if not same_conversation(load_state(), payload):
            snapshot(payload)
        return emit({})
    if name in STOP_EVENTS or "loop_count" in payload or "stop_hook_active" in payload or "status" in payload:
        return on_stop(agent, payload)
    return emit({})


def on_stop(agent: str, payload: dict) -> int:
    if allow_stop(payload):
        return emit({})
    state = load_state()
    if not same_conversation(state, payload):
        snapshot(payload)
        return emit({})
    if continuing(payload):
        return emit({})
    current = collect_hits()
    fresh = newer(current, counter_from(state.get("hits")))
    if "modified_files" in payload and isinstance(payload["modified_files"], list):
        fresh = [item for item in fresh if covers(payload["modified_files"], item[0])]
    pending = newer(fresh, counter_from(state.get("reported")))
    if not pending:
        return emit({})
    reported = list(state.get("reported") or [])
    reported.extend(pairs(pending))
    state["reported"] = reported
    save_state(state)
    return emit(block_payload(agent, format_hits(pending[:HIT_LIMIT]) + extra_count(pending)))


def allow_stop(payload: dict) -> bool:
    if payload.get("status") in {"aborted", "error"}:
        return True
    if payload.get("terminationReason") in {"USER_CANCELED", "ERROR"}:
        return True
    return payload.get("fullyIdle") is False


def continuing(payload: dict) -> bool:
    if payload.get("stop_hook_active") is True or payload.get("stop_hook_active") == "true":
        return True
    if payload.get("continuationActive") is True or payload.get("continuationActive") == "true":
        return True
    if positive_count(payload.get("loop_count")) or positive_count(payload.get("executionNum")):
        return True
    return False


def positive_count(count: object) -> bool:
    if isinstance(count, bool):
        return False
    if isinstance(count, (int, float)):
        return count > 0
    if isinstance(count, str) and count.isdigit():
        return int(count) > 0
    return False


def snapshot(payload: dict) -> None:
    save_state({
        "conversation_id": conversation_key(payload),
        "hits": pairs(collect_hits()),
        "reported": [],
    })


def newer(hits: list[tuple[str, int, str]], seen: Counter) -> list[tuple[str, int, str]]:
    found: Counter = Counter()
    fresh: list[tuple[str, int, str]] = []
    for path, line_no, line in hits:
        key = (path, line)
        found[key] += 1
        if found[key] > seen[key]:
            fresh.append((path, line_no, line))
    return fresh


def pairs(hits: list[tuple[str, int, str]]) -> list[list[str]]:
    return [[path, line] for path, _line_no, line in hits]


def counter_from(rows: object) -> Counter:
    counts: Counter = Counter()
    if not isinstance(rows, list):
        return counts
    for row in rows:
        if isinstance(row, list) and len(row) == 2 and isinstance(row[0], str) and isinstance(row[1], str):
            counts[(row[0], row[1])] += 1
    return counts


def extra_count(hits: list[tuple[str, int, str]]) -> str:
    if len(hits) <= HIT_LIMIT:
        return ""
    return f"\n还有 {len(hits) - HIT_LIMIT} 处"


def block_payload(agent: str, message: str) -> dict:
    if agent == "cursor":
        return {"followup_message": message}
    if agent == "antigravity":
        return {"decision": "continue", "reason": message}
    if agent == "gemini":
        return {"decision": "deny", "reason": message}
    return {"decision": "block", "reason": message}


def covers(modified: list[str], hit_path: str) -> bool:
    hit = normalize(hit_path)
    root = Path.cwd()
    for raw in modified:
        if not isinstance(raw, str):
            continue
        item = normalize(raw)
        if item == hit or item.endswith("/" + hit):
            return True
        path = Path(raw)
        if not path.is_absolute():
            continue
        try:
            rel = path.resolve().relative_to(root.resolve())
        except (OSError, ValueError):
            continue
        if normalize(rel.as_posix()) == hit:
            return True
    return False


def normalize(path: str) -> str:
    text = path.replace("\\", "/").strip()
    while text.startswith("./"):
        text = text[2:]
    return text


def same_conversation(state: dict | None, payload: dict) -> bool:
    if not isinstance(state, dict):
        return False
    return str(state.get("conversation_id") or "") == conversation_key(payload)


def conversation_key(payload: dict) -> str:
    return str(
        payload.get("rootConversationId")
        or payload.get("conversation_id")
        or payload.get("conversationId")
        or payload.get("session_id")
        or ""
    )


def state_path() -> Path | None:
    git_dir = git_ok("rev-parse", "--absolute-git-dir")
    if not git_dir:
        return None
    return Path(git_dir) / "dune-comment-state.json"


def load_state() -> dict | None:
    path = state_path()
    if path is None or not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def save_state(data: dict) -> None:
    path = state_path()
    if path is None:
        return
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def read_payload() -> dict | None:
    if sys.stdin.isatty():
        return {}
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    return data


def emit(payload: dict) -> int:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return 0


def inside_repo() -> bool:
    if git_ok("rev-parse", "--is-inside-work-tree") != "true":
        return False
    top = git_ok("rev-parse", "--show-toplevel")
    if not top:
        return False
    os.chdir(top)
    return True


def git_ok(*args: str) -> str:
    text = git_text(*args)
    return "" if text is None else text.strip()


def git_text(*args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args],
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
    except FileNotFoundError:
        return None
    if result.returncode != 0:
        return None
    return result.stdout


if __name__ == "__main__":
    raise SystemExit(main())
