#!/usr/bin/env python3
"""扫描当前目录，打印项目现状和本机已安装的上游技能路径。"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


SKIP_DIRS = {
    ".git",
    ".gradle",
    ".idea",
    ".next",
    ".nuxt",
    ".turbo",
    ".vscode",
    ".venv",
    "__pycache__",
    "DerivedData",
    "Pods",
    "build",
    "coverage",
    "dist",
    "node_modules",
    "out",
    "skills",
    "target",
    "vendor",
    "venv",
}

JUNK_FILES = {".ds_store", "thumbs.db", "desktop.ini"}

EMPTY_ROOT_FILES = {
    ".editorconfig",
    ".gitattributes",
    ".gitignore",
    "copying",
    "license",
    "license.md",
    "readme",
    "readme.md",
    "readme.rst",
}

CODE_EXT = {
    ".c": "C",
    ".cc": "C++",
    ".cpp": "C++",
    ".cs": "C#",
    ".cxx": "C++",
    ".dart": "Dart",
    ".go": "Go",
    ".java": "Java",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".mjs": "JavaScript",
    ".php": "PHP",
    ".py": "Python",
    ".rb": "Ruby",
    ".rs": "Rust",
    ".swift": "Swift",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
}

MANIFEST_LANG = {
    "cargo.toml": "Rust",
    "cmakelists.txt": "C++",
    "composer.json": "PHP",
    "gemfile": "Ruby",
    "go.mod": "Go",
    "mix.exs": "Elixir",
    "package.swift": "Swift",
    "pipfile": "Python",
    "pom.xml": "Java",
    "pubspec.yaml": "Dart",
    "pyproject.toml": "Python",
    "requirements.txt": "Python",
    "setup.py": "Python",
}

JS_FRAMEWORKS = {
    "@angular/core": "Angular",
    "@nestjs/core": "NestJS",
    "@ray-js/ray": "Ray",
    "astro": "Astro",
    "electron": "Electron",
    "expo": "Expo",
    "express": "Express",
    "fastify": "Fastify",
    "hono": "Hono",
    "next": "Next.js",
    "nuxt": "Nuxt",
    "react": "React",
    "react-native": "React Native",
    "svelte": "Svelte",
    "tailwindcss": "Tailwind",
    "vite": "Vite",
    "vue": "Vue",
}

PY_FRAMEWORKS = ("django", "fastapi", "flask")
GO_FRAMEWORKS = {
    "github.com/gin-gonic/gin": "Gin",
    "github.com/gofiber/fiber": "Fiber",
    "github.com/labstack/echo": "Echo",
}
RUST_FRAMEWORKS = {"actix-web": "Actix", "axum": "Axum", "rocket": "Rocket"}

MAX_FILES = 8000
MAX_DEPTH = 6
AI_RULE_FILES = {
    "agents.md",
    "claude.md",
    "gemini.md",
    ".cursorrules",
    ".windsurfrules",
    ".clinerules",
}
AI_RULE_MD_DIRS = (
    ".claude/rules/",
    ".github/instructions/",
    ".windsurf/rules/",
    ".clinerules/",
    ".gemini/",
    ".agent/rules/",
    ".agents/rules/",
    ".trae/rules/",
    ".roo/rules/",
    ".kiro/steering/",
)
HOOK_CONFIG_FILES = {
    ".agents/hooks.json",
    ".cursor/hooks.json",
    ".codex/hooks.json",
    ".windsurf/hooks.json",
}
HOOK_SETTINGS_FILES = {
    ".claude/settings.json",
    ".claude/settings.local.json",
    ".gemini/settings.json",
}
UPSTREAM_NAMES = (
    "grill-with-docs",
    "improve-codebase-architecture",
    "guard",
)
PSTACK_SKILL_NAMES = (
    "pstack",
    "poteto-mode",
    "architect",
    "interrogate",
    "create-verification-skill",
    "maintain-verification-skill",
    "tdd",
)
PSTACK_PRIMARY = (
    "create-verification-skill",
    "maintain-verification-skill",
    "tdd",
    "interrogate",
    "architect",
    "poteto-mode",
    "pstack",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="扫描当前目录，输出项目现状 JSON。")
    parser.add_argument("path", nargs="?", default=".", help="要扫描的目录，默认当前目录")
    args = parser.parse_args(argv)
    root = Path(args.path).expanduser()
    if not root.is_dir():
        print(f"目录不存在：{root}", file=sys.stderr)
        return 2
    payload = scan(root.resolve())
    _write_json(payload)
    return 0


def scan(root: Path, home: Path | None = None, env: dict | None = None) -> dict:
    state = {
        "old": False,
        "languages": set(),
        "frameworks": set(),
        "requirements": False,
        "architecture": False,
        "lint": False,
        "security_strong": False,
        "security_weak": False,
        "testing_strong": False,
        "testing_weak": False,
        "deploy": False,
        "root_index": False,
        "ai_rules": set(),
        "hooks": set(),
        "files": 0,
    }
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        depth = len(current.relative_to(root).parts)
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
        if depth >= MAX_DEPTH:
            dirnames.clear()
        for dirname in dirnames:
            note_dir(state, dirname)
        for name in filenames:
            if state["files"] >= MAX_FILES:
                break
            if name.lower() in JUNK_FILES:
                continue
            state["files"] += 1
            path = current / name
            rel = path.relative_to(root).as_posix()
            note_file(state, path, rel, name)
        if state["files"] >= MAX_FILES:
            break
    return {
        "project": "老项目" if state["old"] else "空项目",
        "languages": sorted(state["languages"]),
        "frameworks": sorted(state["frameworks"]),
        "modules": {
            "需求文档": flag(state["requirements"]),
            "架构/Lint": flag(state["architecture"] or state["lint"]),
            "安全配置": module_status(state["security_strong"], state["security_weak"]),
            "测试/验证": module_status(state["testing_strong"], state["testing_weak"]),
            "部署运维": flag(state["deploy"]),
            "根索引文件": flag(state["root_index"]),
        },
        "ai_rules": sorted(state["ai_rules"]),
        "hooks": sorted(state["hooks"]),
        "upstream": find_upstream(home, env),
    }


def note_dir(state: dict, name: str) -> None:
    state["old"] = True
    lower = name.lower()
    if lower in {"test", "tests", "__tests__"}:
        state["testing_weak"] = True
    if lower in {"adr", "architecture"}:
        state["architecture"] = True
    if name.endswith((".xcodeproj", ".xcworkspace")):
        state["frameworks"].add("iOS")


def flag(present: bool) -> str:
    return "已有" if present else "缺失"


def module_status(strong: bool, weak: bool) -> str:
    if strong:
        return "已有"
    if weak:
        return "已有（待核对）"
    return "缺失"


def note_file(state: dict, path: Path, rel: str, name: str) -> None:
    lower = name.lower()
    if rel.lower() not in EMPTY_ROOT_FILES:
        state["old"] = True
    ext = path.suffix.lower()
    if ext in CODE_EXT and ".config." not in lower:
        state["languages"].add(CODE_EXT[ext])
    if lower in MANIFEST_LANG:
        state["languages"].add(MANIFEST_LANG[lower])
    if lower.endswith(".csproj") or lower.endswith(".sln"):
        state["languages"].add("C#")
    if lower in {"build.gradle", "build.gradle.kts"}:
        state["languages"].add("Java")
    if ext == ".vue":
        state["frameworks"].add("Vue")
    if lower == "package.json":
        read_package_json(state, path)
    elif lower in {"requirements.txt", "pyproject.toml", "pipfile"}:
        read_python_manifest(state, path)
    elif lower == "go.mod":
        read_text_frameworks(state, path, GO_FRAMEWORKS)
    elif lower == "cargo.toml":
        read_text_frameworks(state, path, RUST_FRAMEWORKS)
    elif lower == "pubspec.yaml" and file_has(path, "flutter:"):
        state["frameworks"].add("Flutter")
    elif lower == "gemfile" and file_has(path, "rails"):
        state["frameworks"].add("Rails")
    elif lower == "composer.json":
        read_composer(state, path)
    elif lower in {"pom.xml", "build.gradle", "build.gradle.kts"} and file_has(path, "springframework"):
        state["frameworks"].add("Spring")
    if lower == "androidmanifest.xml":
        state["frameworks"].add("Android")
    elif lower in {"build.gradle", "build.gradle.kts"} and "com.android" in read_head(path, 4000).lower():
        state["frameworks"].add("Android")
    if lower == "podfile":
        state["frameworks"].add("iOS")
    if lower.startswith("tailwind.config."):
        state["frameworks"].add("Tailwind")
    if lower == ".gitignore" and gitignore_ignores_env(read_head(path, 200_000)):
        state["security_weak"] = True
    if is_requirements(path, rel):
        state["requirements"] = True
    if is_architecture(rel):
        state["architecture"] = True
    if is_lint(lower) or (lower == "pyproject.toml" and file_has_any(path, ("[tool.ruff]", "[tool.black]"))):
        state["lint"] = True
    if is_security(rel, lower):
        state["security_strong"] = True
    if is_testing(rel, lower) or (lower == "pyproject.toml" and file_has(path, "[tool.pytest")):
        state["testing_strong"] = True
    if is_deploy(rel, lower):
        state["deploy"] = True
    if "/" not in rel and lower in {"agents.md", "claude.md"}:
        state["root_index"] = True
    if is_ai_rule(rel, lower):
        state["ai_rules"].add(rel)
    if is_hook_config(path, rel, lower):
        state["hooks"].add(rel)


def read_package_json(state: dict, path: Path) -> None:
    data = load_json(path)
    if not isinstance(data, dict):
        return
    deps = {}
    for key in ("dependencies", "devDependencies"):
        value = data.get(key)
        if isinstance(value, dict):
            deps.update(value)
    names = {name.lower() for name in deps}
    if "typescript" in names or (path.parent / "tsconfig.json").is_file():
        state["languages"].add("TypeScript")
    elif not any(item == "TypeScript" for item in state["languages"]):
        state["languages"].add("JavaScript")
    for dep, label in JS_FRAMEWORKS.items():
        if dep in names:
            state["frameworks"].add(label)
    scripts = data.get("scripts")
    if isinstance(scripts, dict):
        test = scripts.get("test")
        if isinstance(test, str) and "no test specified" not in test:
            state["testing_strong"] = True


def read_python_manifest(state: dict, path: Path) -> None:
    text = read_head(path, 200_000).lower()
    for name in PY_FRAMEWORKS:
        if f"{name}" in text:
            state["frameworks"].add(name.capitalize() if name != "fastapi" else "FastAPI")


def read_text_frameworks(state: dict, path: Path, mapping: dict[str, str]) -> None:
    text = read_head(path, 200_000).lower()
    for needle, label in mapping.items():
        if needle in text:
            state["frameworks"].add(label)


def read_composer(state: dict, path: Path) -> None:
    data = load_json(path)
    if not isinstance(data, dict):
        return
    require = data.get("require")
    if not isinstance(require, dict):
        return
    names = {name.lower() for name in require}
    if "laravel/framework" in names:
        state["frameworks"].add("Laravel")
    if any(name.startswith("symfony/") for name in names):
        state["frameworks"].add("Symfony")


def is_requirements(path: Path, rel: str) -> bool:
    parts = rel.split("/")
    if len(parts) != 3 or parts[0].lower() != "docs" or parts[1].lower() != "specs":
        return False
    if not parts[2].lower().endswith(".md"):
        return False
    return bool(read_head(path, 200_000).strip())


def gitignore_ignores_env(text: str) -> bool:
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        token = line.replace("\\", "/").lstrip("/")
        if token in {".env", ".env.*", ".env*", "**/.env", "**/.env.*", "*.env"}:
            return True
        name = token.split("/")[-1]
        if name in {".env", ".env.*", ".env*", "*.env"}:
            return True
    return False


def is_architecture(rel: str) -> bool:
    name = rel.split("/")[-1].lower()
    parts = [part.lower() for part in rel.split("/")[:-1]]
    if name == "architecture.md":
        return "/" not in rel
    if name == "design.md":
        return True
    if name.startswith("adr-") and name.endswith(".md"):
        return True
    return "adr" in parts or "architecture" in parts


def is_lint(name: str) -> bool:
    if name.startswith(".eslintrc") or name.startswith("eslint.config."):
        return True
    if name.startswith(".prettierrc") or name.startswith("prettier.config."):
        return True
    return name in {
        ".clang-format",
        ".flake8",
        ".golangci.yaml",
        ".golangci.yml",
        ".pylintrc",
        ".rubocop.yml",
        "analysis_options.yaml",
        "biome.json",
        "checkstyle.xml",
        "clippy.toml",
        "detekt.yml",
        "golangci.yml",
        "phpcs.xml",
        "pylintrc",
        "ruff.toml",
        "rustfmt.toml",
    }


def is_security(rel: str, name: str) -> bool:
    if name == "security.md":
        return "/" not in rel
    if name in {
        ".gitleaks.toml",
        ".semgrep.yml",
        ".snyk",
        "bearer.yml",
        "dependabot.yaml",
        "dependabot.yml",
        "gitleaks.toml",
        "renovate.json",
        "semgrep.yml",
        "sonar-project.properties",
        "trivy.yaml",
    }:
        return True
    if not rel.lower().startswith(".github/workflows/"):
        return False
    return any(token in name for token in ("codeql", "gitleak", "security", "semgrep", "trivy"))


def is_testing(rel: str, name: str) -> bool:
    if name.startswith("test_") and name.endswith(".py"):
        return True
    if name.endswith(("_test.go", "_test.py", "_test.rs")) or ".test." in name or ".spec." in name:
        return True
    if name in {"conftest.py", "phpunit.xml", "phpunit.xml.dist", "pytest.ini"}:
        return True
    if name.startswith(("cypress.config.", "jest.config.", "playwright.config.", "vitest.config.")):
        return True
    return rel.lower().startswith(".github/workflows/") and name in {
        "ci.yaml",
        "ci.yml",
        "test.yaml",
        "test.yml",
    }


def is_deploy(rel: str, _name: str) -> bool:
    parts = rel.split("/")
    if len(parts) != 2 or parts[0].lower() != "docs":
        return False
    doc = parts[1].lower()
    if not doc.endswith(".md"):
        return False
    return doc == "deployment-guide.md" or doc.startswith("deploy")


def is_ai_rule(rel: str, name: str) -> bool:
    # 识别主流 AI 工具的项目级规则文件，避免把 README、业务文档或 PR 模板纳入清理范围
    if name in AI_RULE_FILES:
        return True
    rel_lower = rel.lower()
    if rel_lower == ".github/copilot-instructions.md":
        return True
    if rel_lower.startswith(".cursor/rules/") and name.endswith((".md", ".mdc")):
        return True
    return rel_lower.startswith(AI_RULE_MD_DIRS) and name.endswith(".md")


def is_hook_config(path: Path, rel: str, name: str) -> bool:
    # 识别主流宿主钩子配置；settings.json 类文件仅在实际包含非空 hooks 字段时计入
    rel_lower = rel.lower()
    if rel_lower in HOOK_CONFIG_FILES:
        return True
    if rel_lower.startswith(".github/hooks/") and name.endswith(".json"):
        return True
    if rel_lower in HOOK_SETTINGS_FILES:
        data = load_json(path)
        return isinstance(data, dict) and bool(data.get("hooks"))
    return False


def skill_roots(
    home: Path | None = None, env: dict | None = None, include_pi: bool = False
) -> tuple[Path, ...]:
    base = Path(home) if home is not None else Path.home()
    environment = env if env is not None else os.environ
    raw = environment.get("CLAUDE_CONFIG_DIR", "")
    claude_base = raw.strip() if isinstance(raw, str) else ""
    claude = Path(claude_base) if claude_base else base / ".claude"
    roots = (
        base / ".cursor" / "skills",
        claude / "skills",
        base / ".agents" / "skills",
    )
    return roots + ((base / ".pi" / "agent" / "skills"),) if include_pi else roots


def find_upstream(home: Path | None = None, env: dict | None = None) -> dict:
    cursor_root, claude_root, agents_root, pi_root = skill_roots(home, env, include_pi=True)
    cursor_found, cursor_pstack = search_roots([cursor_root, agents_root])
    claude_found, claude_pstack = search_roots([claude_root])
    pi_found, pi_pstack = search_roots([pi_root])
    result = {}
    for name in UPSTREAM_NAMES:
        result[name] = {
            "cursor": cursor_found.get(name),
            "claude": claude_found.get(name),
            "pi": pi_found.get(name),
        }
    result["pstack"] = {
        "cursor": primary_pstack(cursor_pstack),
        "claude": primary_pstack(claude_pstack),
        "pi": primary_pstack(pi_pstack),
        "map": {"cursor": cursor_pstack, "claude": claude_pstack, "pi": pi_pstack},
    }
    return result


def primary_pstack(paths: dict[str, str]) -> str | None:
    for name in PSTACK_PRIMARY:
        if name in paths:
            return paths[name]
    return None


def search_roots(roots: list[Path]) -> tuple[dict[str, str], dict[str, str]]:
    found: dict[str, str] = {}
    ranks: dict[str, tuple] = {}
    pstack: dict[str, str] = {}
    pstack_ranks: dict[str, tuple] = {}
    for root in roots:
        if not root.is_dir():
            continue
        seen_dirs = 0
        seen_real: set[str] = set()
        for dirpath, dirnames, _filenames in os.walk(root, followlinks=True):
            real = os.path.realpath(dirpath)
            if real in seen_real:
                dirnames.clear()
                continue
            seen_real.add(real)
            seen_dirs += 1
            current = Path(dirpath)
            try:
                depth = len(current.relative_to(root).parts)
            except ValueError:
                depth = 0
            dirnames[:] = [name for name in dirnames if name not in {".git", "node_modules"}]
            if depth >= 5 or seen_dirs > 2000:
                dirnames.clear()
            note_upstream(current, found, ranks)
            note_pstack(current, pstack, pstack_ranks)
    return found, pstack


def note_upstream(current: Path, found: dict[str, str], ranks: dict[str, tuple]) -> None:
    for name in UPSTREAM_NAMES:
        if name in found and ranks.get(name, (99,))[0] == 0:
            continue
        if not accept_upstream(current, name):
            continue
        rank = upstream_rank(current)
        if name not in ranks or rank < ranks[name]:
            found[name] = str(current)
            ranks[name] = rank


def note_pstack(current: Path, found: dict[str, str], ranks: dict[str, tuple]) -> None:
    name = current.name
    if name not in PSTACK_SKILL_NAMES or not accept_pstack_dir(current):
        return
    rank = upstream_rank(current)
    if name not in ranks or rank < ranks[name]:
        found[name] = str(current)
        ranks[name] = rank


def accept_pstack_dir(path: Path) -> bool:
    if path.name == "pstack":
        return _is_pstack(path)
    return (path / "SKILL.md").is_file()


def accept_upstream(path: Path, name: str) -> bool:
    return path.name == name and (path / "SKILL.md").is_file()


def _is_pstack(path: Path) -> bool:
    if path.name != "pstack" and path.parent.name != "pstack":
        return False
    if (path / "SKILL.md").is_file():
        return True
    if (path / ".cursor-plugin").exists() or (path / ".claude-plugin").exists() or (path / "plugin.json").is_file():
        return True
    skills = path / "skills"
    if not skills.is_dir():
        return False
    try:
        for child in skills.iterdir():
            if child.is_dir() and (child / "SKILL.md").is_file():
                return True
    except OSError:
        return False
    return False


def upstream_rank(path: Path) -> tuple:
    text = str(path).lower()
    prefer = 0 if f"{os.sep}.cursor{os.sep}skills{os.sep}" in text or f"{os.sep}.claude{os.sep}skills{os.sep}" in text else 1
    try:
        mtime = path.stat().st_mtime
    except OSError:
        mtime = 0
    return (prefer, len(path.parts), -mtime)


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def read_head(path: Path, limit: int) -> str:
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as handle:
            return handle.read(limit)
    except OSError:
        return ""


def file_has(path: Path, needle: str) -> bool:
    return needle.lower() in read_head(path, 200_000).lower()


def file_has_any(path: Path, needles: tuple[str, ...]) -> bool:
    text = read_head(path, 200_000).lower()
    return any(needle.lower() in text for needle in needles)


def _write_json(payload: dict) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    raise SystemExit(main())
