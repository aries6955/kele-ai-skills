#!/usr/bin/env python3
"""安装或更新 grill-me、pstack、gstack 等上游技能。只使用 Python 标准库。"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


MATTOCOCK_URL = "https://github.com/mattpocock/skills.git"
GSTACK_URL = "https://github.com/garrytan/gstack.git"
PSTACK_MARKET = "cursor/plugins"
PSTACK_ID = "pstack@cursor-plugins"

# grill-me、grill-with-docs、improve-codebase-architecture 会调用后面三项，缺了命令是空的。
MATTOCOCK_SKILLS = (
    ("skills/productivity/grill-me", "grill-me"),
    ("skills/productivity/grilling", "grilling"),
    ("skills/engineering/grill-with-docs", "grill-with-docs"),
    ("skills/engineering/domain-modeling", "domain-modeling"),
    ("skills/engineering/improve-codebase-architecture", "improve-codebase-architecture"),
    ("skills/engineering/codebase-design", "codebase-design"),
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="安装或更新上游技能。")
    parser.add_argument("action", choices=("install", "update"))
    parser.add_argument(
        "--only",
        default="all",
        help="all、mattpocock、pstack、gstack，可以用逗号分隔",
    )
    args = parser.parse_args(argv)
    selected = parse_only(args.only)
    if selected is None:
        return 2
    failures: list[str] = []
    if not publish_local():
        failures.append("kele")
    if "mattpocock" in selected:
        if not sync_mattpocock():
            failures.append("mattpocock/skills")
    if "pstack" in selected:
        if not sync_pstack(args.action):
            failures.append("pstack")
    if "gstack" in selected:
        if not sync_gstack(args.action):
            failures.append("gstack")
    print("")
    if failures:
        print("这些没有完成：" + "、".join(failures))
        return 1
    print("已处理完。新开一个对话，输入 /kele 。")
    print("Cursor 里如果同一个名字出现两次，选哪个都可以。")
    print("pstack 在 Cursor 里还需要输入 /add-plugin pstack ，然后输入 /setup-pstack 。")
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
        print("只能填写 all、mattpocock、pstack、gstack。grill-me、grill-with-docs、improve-codebase-architecture 会一起安装。", file=sys.stderr)
        return None
    selected = {aliases[item] for item in parts}
    if "all" in selected:
        return {"mattpocock", "pstack", "gstack"}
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


def sync_pstack(action: str) -> bool:
    print("正在同步 pstack")
    print("Cursor 请在对话里输入 /add-plugin pstack")
    if action == "install":
        print("装好后输入 /setup-pstack")
    claude = shutil.which("claude")
    if claude is None:
        print("没有找到 claude 命令。Claude Code 里请输入：")
        print("/plugin marketplace add cursor/plugins")
        if action == "update":
            print("/plugin update pstack@cursor-plugins")
        else:
            print("/plugin install pstack@cursor-plugins")
        return True
    run([claude, "plugin", "marketplace", "add", PSTACK_MARKET, "--scope", "user"])
    if action == "update":
        result = run([claude, "plugin", "update", PSTACK_ID, "--scope", "user", "-y"])
        if result.returncode != 0:
            result = run([claude, "plugin", "install", PSTACK_ID, "--scope", "user", "-y"])
    else:
        result = run([claude, "plugin", "install", PSTACK_ID, "--scope", "user", "-y"])
    if result.returncode != 0:
        print("Claude Code 的 pstack 命令没有成功。可以稍后把上面的命令再跑一次。", file=sys.stderr)
        return False
    print("Claude Code 的 pstack 已处理。")
    return True


def sync_gstack(action: str) -> bool:
    print("正在同步 gstack")
    if shutil.which("git") is None:
        print("请先安装 Git：https://git-scm.com/downloads", file=sys.stderr)
        return False
    if shutil.which("bun") is None:
        print("没有找到 Bun，跳过 gstack。安装后再运行：https://bun.sh")
        print_gstack_commands()
        return True
    if os.name == "nt" and shutil.which("node") is None:
        print("Windows 上运行 gstack 还需要 Node.js：https://nodejs.org")
        print_gstack_commands()
        return True
    bash = find_bash()
    if bash is None:
        print("没有找到 Git Bash，跳过 gstack 的 setup。")
        print_gstack_commands()
        return True
    checkout = existing_gstack() or (Path.home() / "gstack")
    if not (checkout / ".git").is_dir():
        if not fetch_repo(GSTACK_URL, checkout, hard_reset=False, single_branch=True):
            return False
    elif action == "update":
        result = run(["git", "-C", str(checkout), "pull", "--ff-only"], env=git_env())
        if result.returncode != 0:
            print("gstack 代码未能快进，继续用当前这份运行 setup。")
    print("gstack 的 setup 可能要几分钟。")
    ok = True
    for host in ("claude", "cursor"):
        if not run_gstack_setup(bash, checkout, host):
            print(f"gstack 安装到 {host} 失败。", file=sys.stderr)
            ok = False
    if ok:
        print(f"gstack 已处理：{checkout}")
    return ok


def print_gstack_commands() -> None:
    print("git clone --single-branch --depth 1 https://github.com/garrytan/gstack.git ~/gstack")
    print("cd ~/gstack && bash ./setup --host claude")
    print("cd ~/gstack && bash ./setup --host cursor")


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


def existing_gstack() -> Path | None:
    for candidate in (
        Path.home() / "gstack",
        Path.home() / ".claude" / "skills" / "gstack",
        Path.home() / ".cursor" / "skills" / "gstack",
        Path.home() / ".gstack" / "repos" / "gstack",
    ):
        if (candidate / ".git").is_dir() and (candidate / "setup").is_file():
            return candidate
    return None


def find_bash() -> str | None:
    if os.name != "nt":
        return shutil.which("bash")
    program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    program_files_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    for candidate in (
        Path(program_files) / "Git" / "bin" / "bash.exe",
        Path(program_files_x86) / "Git" / "bin" / "bash.exe",
    ):
        if candidate.is_file():
            return str(candidate)
    found = shutil.which("bash")
    if found and "system32" not in found.lower():
        return found
    return None


def run_gstack_setup(bash: str, checkout: Path, host: str) -> bool:
    if host not in {"claude", "cursor"}:
        return False
    quoted = sh_quote(to_bash_path(checkout, bash))
    result = run([bash, "-lc", f"cd {quoted} && ./setup --host {host}"], env=git_env())
    return result.returncode == 0


def to_bash_path(path: Path, bash: str) -> str:
    if os.name != "nt":
        return str(path)
    drive, rest = os.path.splitdrive(str(path.resolve()))
    rest = rest.replace("\\", "/")
    prefix = "/mnt/" if "system32" in bash.lower() else "/"
    return f"{prefix}{drive[0].lower()}{rest}"


def sh_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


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
