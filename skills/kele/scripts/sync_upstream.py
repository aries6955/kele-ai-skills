#!/usr/bin/env python3
"""安装或更新精选的轻量上游技能。grill-me 正文先从 GitHub 拉取，再写入已安装的 kele。只使用 Python 标准库。"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path


MATTOCOCK_URL = "https://github.com/mattpocock/skills.git"
GSTACK_URL = "https://github.com/garrytan/gstack.git"
GRILL_ME_URL = "https://raw.githubusercontent.com/kuidream/kele-ai-skills/main/skills/grill-me/SKILL.md"
PSTACK_URL = "https://github.com/cursor/plugins.git"

MATTOCOCK_SKILLS = (
    ("skills/engineering/grill-with-docs", "grill-with-docs"),
    ("skills/engineering/improve-codebase-architecture", "improve-codebase-architecture"),
)
PSTACK_CORE = (
    "poteto-mode",
    "architect",
    "interrogate",
    "create-verification-skill",
    "maintain-verification-skill",
    "tdd",
)
GSTACK_SKILLS = ("guard",)
EXPLICIT_SKILL = re.compile(r"(?m)^disable-model-invocation:\s*['\"]?true['\"]?\s*$")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="安装或更新上游技能。")
    parser.add_argument("action", choices=("install", "update"))
    parser.add_argument(
        "--only",
        default="all",
        help="all、mattpocock、pstack、gstack，可以用逗号分隔",
    )
    parser.add_argument("--with-gstack", action="store_true", help="额外安装 gstack 的 guard，不运行 bun")
    args = parser.parse_args(argv)
    selected = parse_only(args.only)
    if selected is None:
        return 2
    if args.with_gstack:
        selected.add("gstack")
    failures: list[str] = []
    if not publish_local():
        failures.append("kele")
    if "mattpocock" in selected:
        if not sync_mattpocock():
            failures.append("mattpocock/skills")
    if "pstack" in selected:
        if not sync_pstack():
            failures.append("pstack")
    if "gstack" in selected:
        if not sync_gstack():
            failures.append("gstack")
    if not install_grill_me():
        failures.append("grill-me")
    print("")
    if failures:
        print("这些没有完成：" + "、".join(failures))
        return 1
    print("已处理完。新开一个对话，输入 /kele 。/kele 后面是新增功能时，会先按已固化的 grill-me 追问。不输入 /kele 不会进入 grill-me。")
    print("Cursor 里如果同一个名字出现两次，选哪个都可以。")
    return 0


def parse_only(raw: str) -> set[str] | None:
    aliases = {
        "all": "all",
        "gstack": "gstack",
        "grill-me": "mattpocock",
        "grill-with-docs": "mattpocock",
        "improve-codebase-architecture": "mattpocock",
        "mattpocock": "mattpocock",
        "pstack": "pstack",
    }
    parts = {item.strip().lower() for item in raw.split(",") if item.strip()}
    if not parts or any(item not in aliases for item in parts):
        print("只能填写 all、mattpocock、pstack、gstack。grill-with-docs 和 improve-codebase-architecture 会一起安装。grill-me 先从 GitHub 拉取，失败再用仓库里的正文。", file=sys.stderr)
        return None
    selected = {aliases[item] for item in parts}
    if "all" in selected:
        return {"mattpocock", "pstack"}
    return selected


def sync_mattpocock() -> bool:
    print("正在同步 mattpocock/skills")
    if shutil.which("git") is None:
        print("请先安装 Git：https://git-scm.com/downloads", file=sys.stderr)
        return False
    cache = Path.home() / ".cache" / "kele-skill" / "src" / "mattpocock-skills"
    if not fetch_repo(MATTOCOCK_URL, cache, hard_reset=True):
        return False
    copied = []
    for rel, name in MATTOCOCK_SKILLS:
        source = cache / rel
        if not (source / "SKILL.md").is_file():
            print(f"上游目录变了，找不到 {rel}", file=sys.stderr)
            return False
        if not copy_skill(source, name):
            return False
        copied.append(name)
    print("已安装：" + "、".join(copied))
    return True


def sync_pstack() -> bool:
    print("正在同步 pstack 的显式技能")
    if shutil.which("git") is None:
        print("请先安装 Git：https://git-scm.com/downloads", file=sys.stderr)
        return False
    cache = Path.home() / ".cache" / "kele-skill" / "src" / "cursor-plugins"
    if not fetch_sparse(PSTACK_URL, cache, ["pstack/skills"]):
        return False
    copied = []
    for name in PSTACK_CORE:
        source = cache / "pstack" / "skills" / name
        skill = source / "SKILL.md"
        if not skill.is_file():
            print(f"上游目录变了，找不到 pstack/skills/{name}", file=sys.stderr)
            return False
        if not explicit_skill(skill):
            print(f"跳过 {name}：没有关闭自动触发。")
            continue
        if not copy_skill(source, name):
            return False
        copied.append(name)
    if not copied:
        print("没有可安装的 pstack 显式技能。", file=sys.stderr)
        return False
    print("已安装：" + "、".join(copied))
    return True


def sync_gstack() -> bool:
    print("正在同步 gstack 的 guard，不运行安装脚本")
    if shutil.which("git") is None:
        print("请先安装 Git：https://git-scm.com/downloads", file=sys.stderr)
        return False
    cache = Path.home() / ".cache" / "kele-skill" / "src" / "gstack"
    if not fetch_repo(GSTACK_URL, cache, hard_reset=True, single_branch=True):
        return False
    copied = []
    for name in GSTACK_SKILLS:
        source = cache / name
        if not (source / "SKILL.md").is_file():
            print(f"找不到 gstack 的 {name}", file=sys.stderr)
            return False
        if not copy_skill(source, name):
            return False
        copied.append(name)
    print("已安装：" + "、".join(copied))
    print("没有运行 gstack 的 setup，也不会执行 bun install。")
    return True


def all_skill_roots(home: Path | None = None) -> tuple[Path, ...]:
    base = Path(home) if home is not None else Path.home()
    return (
        base / ".cursor" / "skills",
        base / ".claude" / "skills",
        base / ".agents" / "skills",
    )


def normalize_grill_me(text: str) -> str:
    if not text or not text.strip():
        raise ValueError("grill-me 正文为空")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if not text.endswith("\n"):
        text += "\n"
    if not text.startswith("---\n"):
        raise ValueError("grill-me 缺少 frontmatter")
    end = text.find("\n---\n", 3)
    if end == -1:
        raise ValueError("grill-me frontmatter 没有结束")
    front = text[:end]
    if not re.search(r"(?m)^name:\s*grill-me\s*$", front):
        raise ValueError("grill-me 名字不对")
    return text


def disable_model_invocation(text: str) -> str:
    normalized = normalize_grill_me(text)
    end = normalized.find("\n---\n", 3)
    front = normalized[:end]
    if re.search(r"(?m)^disable-model-invocation:\s*true\s*$", front):
        return normalized
    if re.search(r"(?m)^disable-model-invocation:", front):
        front = re.sub(r"(?m)^disable-model-invocation:.*$", "disable-model-invocation: true", front, count=1)
        return front + normalized[end:]
    return front + "\ndisable-model-invocation: true" + normalized[end:]


def local_grill_me_text() -> str | None:
    # 安装包兜底，须与仓库里 skills/grill-me/SKILL.md 是同一份正文。
    path = Path(__file__).resolve().with_name("grill-me-skill.md")
    if not path.is_file():
        print("没有 grill-me 正文，无法安装。", file=sys.stderr)
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        print("无法读取 grill-me 正文。", file=sys.stderr)
        return None
    root = Path(__file__).resolve().parents[3]
    canonical = root / "skills" / "grill-me" / "SKILL.md"
    if (root / "package.json").is_file() and (root / "skills" / "kele" / "SKILL.md").is_file() and canonical.is_file():
        try:
            other = canonical.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            print("无法读取 grill-me 正本。", file=sys.stderr)
            return None
        if other != text:
            print("grill-me 两份正文不一致。", file=sys.stderr)
            return None
    try:
        text = normalize_grill_me(text)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return None
    end = text.find("\n---\n", 3)
    front = text[:end]
    if not re.search(r"(?m)^disable-model-invocation:\s*true\s*$", front):
        print("安装包里的 grill-me 必须关闭自动触发", file=sys.stderr)
        return None
    return text


def fetch_grill_me_text(opener=None) -> str | None:
    open_url = opener or urllib.request.urlopen
    try:
        request = urllib.request.Request(GRILL_ME_URL, headers={"User-Agent": "kele-ai"})
        with open_url(request, timeout=10) as response:
            status = getattr(response, "status", None)
            if status is None:
                status = getattr(response, "code", 200)
            payload = response.read()
    except (OSError, UnicodeError, urllib.error.URLError) as exc:
        print(f"拉取 grill-me 失败：{exc}", file=sys.stderr)
        return None
    if int(status) != 200:
        print(f"拉取 grill-me 失败：{status}", file=sys.stderr)
        return None
    try:
        return normalize_grill_me(payload.decode("utf-8"))
    except (UnicodeError, ValueError) as exc:
        print(f"拉取到的 grill-me 不能用：{exc}", file=sys.stderr)
        return None


def resolve_grill_me_text(opener=None, packaged=None) -> tuple[str | None, str]:
    fetched = fetch_grill_me_text(opener)
    if fetched is not None:
        return fetched, "github"
    load = packaged or local_grill_me_text
    return load(), "package"


def repo_kele_dir() -> Path | None:
    own = Path(__file__).resolve().parents[1]
    if own.name != "kele" or own.parent.name != "skills":
        return None
    repo = own.parent.parent
    if (repo / "package.json").is_file() and (own / "SKILL.md").is_file():
        return own.resolve()
    return None


def installed_kele_dirs(home: Path | None = None) -> list[Path]:
    skip = repo_kele_dir()
    found: list[Path] = []
    seen: set[Path] = set()
    for root in all_skill_roots(home):
        candidate = root / "kele"
        if not (candidate / "SKILL.md").is_file():
            continue
        try:
            real = candidate.resolve()
        except OSError:
            real = candidate
        if skip is not None and real == skip:
            continue
        if real in seen:
            continue
        seen.add(real)
        found.append(candidate)
    return found


def installed_grill_me_files(home: Path | None = None) -> list[Path]:
    files: list[Path] = []
    seen: set[Path] = set()
    for root in all_skill_roots(home):
        path = root / "grill-me" / "SKILL.md"
        if not path.is_file():
            continue
        try:
            real = path.resolve()
        except OSError:
            real = path
        if real in seen:
            continue
        seen.add(real)
        files.append(path)
    return files


def bake_grill_me(text: str, kele_dirs: list[Path]) -> list[Path]:
    written: list[Path] = []
    for directory in kele_dirs:
        dest = directory / "scripts" / "grill-me-skill.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
        print(f"已固化 grill-me -> {dest}")
        written.append(dest)
    return written


def retire_standalone_grill_me(text: str, files: list[Path]) -> list[Path]:
    disabled = disable_model_invocation(text)
    for path in files:
        path.write_text(disabled, encoding="utf-8")
        print(f"已关闭 grill-me 自动触发 -> {path}")
    return files


def install_grill_me(home: Path | None = None, opener=None, packaged=None) -> bool:
    text, source = resolve_grill_me_text(opener, packaged)
    if text is None:
        return False
    kele_dirs = installed_kele_dirs(home)
    bake_grill_me(text, kele_dirs)
    if not kele_dirs:
        print("没有找到已安装的 kele，grill-me 正文没有写入技能目录。")
    if source == "github":
        print("grill-me 正文来自 GitHub。")
    else:
        print("GitHub 上的 grill-me 没有拉取成功，已改用安装包里的正文。")
    retire_standalone_grill_me(text, installed_grill_me_files(home))
    return bool(kele_dirs)


def explicit_skill(path: Path) -> bool:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False
    if not text.startswith("---"):
        return False
    end = text.find("\n---", 3)
    front = text[:end] if end != -1 else text[:2000]
    return EXPLICIT_SKILL.search(front) is not None


def fetch_sparse(url: str, dest: Path, paths: list[str]) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not (dest / ".git").is_dir():
        if dest.exists():
            shutil.rmtree(dest)
        command = ["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", url, str(dest)]
        result = run(command, env=git_env())
        if result.returncode != 0:
            print(f"克隆失败：{url}", file=sys.stderr)
            return False
    elif not fetch_repo(url, dest, hard_reset=True):
        return False
    result = run(["git", "-C", str(dest), "sparse-checkout", "set", *paths], env=git_env())
    if result.returncode != 0:
        print(f"无法只检出 {', '.join(paths)}", file=sys.stderr)
        return False
    return True


def fetch_repo(url: str, dest: Path, hard_reset: bool, single_branch: bool = False) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not (dest / ".git").is_dir():
        if dest.exists():
            shutil.rmtree(dest)
        branch = remote_default_branch(url)
        command = ["git", "clone", "--depth", "1"]
        if single_branch:
            command.append("--single-branch")
        if branch:
            command.extend(["--branch", branch])
        command.extend([url, str(dest)])
        result = run(command, env=git_env())
        if result.returncode != 0:
            print(f"克隆失败：{url}", file=sys.stderr)
            return False
        return True
    branch = remote_default_branch(url) or "main"
    fetch = run(["git", "-C", str(dest), "fetch", "--depth", "1", "origin", branch], env=git_env())
    if fetch.returncode != 0:
        print(f"拉取失败：{url}", file=sys.stderr)
        return False
    if hard_reset:
        reset = run(["git", "-C", str(dest), "reset", "--hard", "FETCH_HEAD"], env=git_env())
        if reset.returncode != 0:
            print(f"更新缓存失败：{dest}", file=sys.stderr)
            return False
    return True


def remote_default_branch(url: str) -> str:
    result = run(["git", "ls-remote", "--symref", url, "HEAD"], env=git_env(), capture=True)
    if result.returncode != 0:
        return ""
    for line in (result.stdout or "").splitlines():
        if line.startswith("ref:"):
            ref = line.split()[1]
            return ref.rsplit("/", 1)[-1]
    return ""


def publish_local() -> bool:
    here = Path(__file__).resolve()
    repo = here.parents[3]
    if here.parents[2].name != "skills" or not (repo / "README.md").is_file():
        print("不是本仓库的检出，跳过复制 kele。请在克隆下来的仓库里运行。")
        return True
    ok = True
    for name in ("kele", "dune-init"):
        source = repo / "skills" / name
        if not (source / "SKILL.md").is_file():
            print(f"{name} 还没有 SKILL.md，这次不复制。")
            continue
        if not copy_skill(source, name):
            ok = False
    return ok


def copy_skill(source: Path, name: str) -> bool:
    if not name.replace("-", "").isalnum() or name.startswith("-") or name.endswith("-") or "--" in name:
        print(f"技能名不合法：{name}", file=sys.stderr)
        return False
    for root in skill_roots():
        root.mkdir(parents=True, exist_ok=True)
        dest = root / name
        if source.resolve() == dest.resolve():
            continue
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(source, dest, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        print(f"已复制 {name} -> {dest}")
    return True


def skill_roots() -> tuple[Path, Path]:
    home = Path.home()
    return (home / ".cursor" / "skills", home / ".claude" / "skills")


def git_env() -> dict[str, str]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def run(command: list[str], env: dict[str, str] | None = None, capture: bool = False) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            env=env,
            text=True,
            capture_output=capture,
            check=False,
        )
    except FileNotFoundError:
        return subprocess.CompletedProcess(command, 127, "", "command not found")


if __name__ == "__main__":
    raise SystemExit(main())
