#!/usr/bin/env python3
"""检查 git diff 新增行和未跟踪源码里的可删注释、文档字符串和 JSX 注释。"""

from __future__ import annotations

import ast
import subprocess
import sys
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
    if git_ok("rev-parse", "--is-inside-work-tree") != "true":
        return 0
    hits: list[str] = []
    seen: set[tuple[str, int, str]] = set()
    added: dict[str, set[int]] = {}
    for args in (("diff", "--unified=0", "--no-color"), ("diff", "--cached", "--unified=0", "--no-color")):
        text = git_text(*args)
        if text is None:
            continue
        for path, line_no, line in parse_diff(text):
            record(hits, seen, path, line_no, line)
            added.setdefault(path, set()).add(line_no)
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
    if not hits:
        return 0
    sys.stdout.write("\n".join(hits) + "\n")
    return 1


def add_hit(hits: list[str], seen: set[tuple[str, int, str]], path: str, line_no: int, line: str) -> None:
    key = (path, line_no, line)
    if key in seen:
        return
    seen.add(key)
    hits.append(f"{path}:{line_no}: {MESSAGE}")


def record(hits: list[str], seen: set[tuple[str, int, str]], path: str, line_no: int, line: str) -> None:
    if skipped(path) or not deletable(line, Path(path).suffix.lower()):
        return
    add_hit(hits, seen, path, line_no, line)


def flag_semantic(hits: list[str], seen: set[tuple[str, int, str]], path: str, line_nos: set[int]) -> None:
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


def trailing_comment(line: str, ext: str) -> bool:
    if ext in SLASH_EXT:
        index = outside_quotes(line, "//")
        if index > 0 and "://" not in line[max(0, index - 8) : index + 3]:
            return bool(line[index + 2 :].strip())
    if ext in HASH_EXT:
        index = outside_quotes(line, "#")
        if index > 0 and line[index - 1].isspace():
            return bool(line[index + 1 :].strip())
    return False


def outside_quotes(line: str, token: str) -> int:
    quote = ""
    escaped = False
    index = 0
    while index < len(line):
        char = line[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = ""
            index += 1
            continue
        if char in {"'", '"'}:
            quote = char
            index += 1
            continue
        if line.startswith(token, index):
            return index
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
