#!/usr/bin/env node
/**
 * Deterministically rebuild the `pi-adapter` branch from the latest
 * `upstream/main`, run tests, and force-push only if upstream moved.
 *
 * Why not rebase: the Pi adapter touches 3 files upstream also edits
 * (package.json, test/installer.test.mjs, README.md), so a rebase hits the
 * version-number conflict on every upstream release. Rebuilding applies the
 * Pi layer as deterministic transforms instead, so version bumps just work.
 *
 * The rebuild machinery (this script, the workflow, and pi-layer/) lives on
 * pi-adapter itself — the fork's default branch, where GitHub schedules
 * Actions. Each run re-reads them from origin/pi-adapter and carries them
 * forward, so the rebuilt branch can rebuild itself next time.
 *
 * Env:
 *   DRY_RUN=1   build and test but do not push
 */

import { execFileSync } from "node:child_process";
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";

const UPSTREAM = "https://github.com/kuidream/kele-ai-skills.git";
const ADAPTER_REF = "origin/pi-adapter";
const dryRun = process.env.DRY_RUN === "1";
const log = (...args) => console.log("[rebuild-pi-adapter]", ...args);

// Files copied verbatim into the rebuilt branch.
const PI_FILES = [
  ".npmignore",
  "CHANGELOG.md",
  "pi/index.mjs",
  "skills/kele/scripts/sync_upstream.py",
  "skills/kele/scripts/discover.py",
  "test/installer.test.mjs",
  "test/pi-package.test.mjs",
  "test/pi_sync_test.py",
];
// Pi-specific skill content that overrides the upstream skills/ files during rebuild.
const PI_SKILL_FILES = [
  "pi-skills/dune-init/SKILL.md",
  "pi-skills/kele/SKILL.md",
  "pi-skills/kele/references/architecture.md",
  "pi-skills/kele/references/security.md",
  "pi-skills/kele/references/testing.md",
];
// Upstream files the Pi layer must remove from the rebuilt tree.
const PI_DELETE = ["skills/kele/references/hooks-init.md"];
// Everything that must survive the rebuild (pi files + rebuild machinery).
const SELF_FILES = [
  ".github/workflows/rebuild-pi-adapter.yml",
  "scripts/rebuild-pi-adapter.mjs",
  ...PI_FILES.map((f) => `pi-layer/${f}`),
  ...PI_SKILL_FILES,
];

const PI_DESCRIPTION =
  "一键安装 kele. 支持 Cursor, Claude Code 和 Pi Agent. /kele 只在输入时运行. 微小改动直接改. 要求先出方案时只出改造计划.";
const PI_README = `## Pi Agent 安装

本仓库同时是一个 Pi package. 安装后 Pi 会直接加载 \`kele\` 和 \`dune-init\`, 并注册 \`/kele\`, \`/dune-init\`, \`/kele-stop\`.

\`\`\`bash
pi install git:github.com/${process.env.GITHUB_REPOSITORY ?? "aries6955/kele-ai-skills"}@pi-adapter
\`\`\`

本地开发安装:

\`\`\`bash
pi install /path/to/kele-ai-skills
\`\`\`

Pi 下输入 \`/kele\` 或 \`/skill:kele\` 都可以. \`/dune-init\` 与 \`/skill:dune-init\` 同理. Pi extension 会注入 Pi 专属规则: 无 Plan 模式, 只使用 \`AGENTS.md\`, 不运行 Cursor/Claude guard hooks, 不使用其它 Agent 的结束钩子.

更新 Pi package:

\`\`\`bash
pi update --extensions
\`\`\`

也可以和 Pi 一起更新:

\`\`\`bash
pi update --all
\`\`\`

Git 安装不要固定到 tag 或 commit, 否则不会跟随分支更新.

`;

function git(args, opts = {}) {
  return execFileSync("git", args, {
    encoding: "utf8",
    stdio: opts.capture ? ["ignore", "pipe", "pipe"] : "inherit",
  });
}

function extractFromAdapter(destRoot) {
  for (const rel of SELF_FILES) {
    const dest = join(destRoot, rel);
    mkdirSync(dirname(dest), { recursive: true });
    const blob = git(["show", `${ADAPTER_REF}:${rel}`], { capture: true });
    writeFileSync(dest, blob);
  }
}

function applyPiLayer(work, srcRoot) {
  // 1. package.json: Pi description + keywords/files/pi manifest + pi-package test
  const pkgPath = join(work, "package.json");
  const pkg = JSON.parse(readFileSync(pkgPath, "utf8"));
  pkg.description = PI_DESCRIPTION;
  pkg.keywords = [...new Set([...(pkg.keywords ?? []), "pi-package"])];
  pkg.files = [...new Set([...(pkg.files ?? []), "skills/", "pi/", "CHANGELOG.md"])];
  pkg.pi = { extensions: ["./pi/index.mjs"], skills: ["./skills/kele", "./skills/dune-init"] };
  pkg.scripts = pkg.scripts ?? {};
  pkg.scripts.test = pkg.scripts.test.replace(
    "node --test test/installer.test.mjs",
    "node --test test/installer.test.mjs test/pi-package.test.mjs",
  );
  writeFileSync(pkgPath, `${JSON.stringify(pkg, null, 2)}\n`);

  // 2. installer.test.mjs is replaced wholesale by the Pi-adapted version from pi-layer/
  // (upstream's version-pinned assertions don't apply to the Pi fork).

  // 3. README.md: Pi install section right before the upstream "## 更新",
  //    and strip the Cursor/Claude-only hooks paragraph (Pi has no hook system).
  const readmePath = join(work, "README.md");
  let readme = readFileSync(readmePath, "utf8");
  readme = readme.replace(/^`\/kele 配置 hooks`[^\n]*\r?\n\r?\n?/m, "");
  if (!readme.includes("## Pi Agent 安装")) {
    const anchor = "## 更新";
    if (!readme.includes(anchor)) throw new Error("README.md: '## 更新' anchor missing");
    writeFileSync(readmePath, readme.replace(anchor, `${PI_README}${anchor}`));
  }

// 4. verbatim Pi files from pi-layer/<rel> → <rel>, and carry pi-layer/ forward
  // so the rebuilt branch keeps the snapshot and can rebuild itself next time.
  for (const rel of PI_FILES) {
    for (const root of [work, join(work, "pi-layer")]) {
      const dest = join(root, rel);
      mkdirSync(dirname(dest), { recursive: true });
      cpSync(join(srcRoot, "pi-layer", rel), dest);
    }
  }

  // 4b. pi-skills/ override: copy pi-skills/<rel> → skills/<rel> (strip the pi-skills/
  // prefix), and carry pi-skills/ forward verbatim so the rebuilt branch can
  // rebuild itself next time.
  for (const rel of PI_SKILL_FILES) {
    const skillsRel = rel.replace(/^pi-skills\//, "skills/");
    const dest = join(work, skillsRel);
    mkdirSync(dirname(dest), { recursive: true });
    cpSync(join(srcRoot, rel), dest);
    const keep = join(work, rel);
    mkdirSync(dirname(keep), { recursive: true });
    cpSync(join(srcRoot, rel), keep);
  }

  // 4c. Pi-only files that upstream still carries but the Pi tree must not have.
  for (const rel of PI_DELETE) {
    rmSync(join(work, rel), { force: true });
  }

  // Rebuild machinery carried forward verbatim.
  for (const rel of SELF_FILES.slice(0, 2)) {
    const dest = join(work, rel);
    mkdirSync(dirname(dest), { recursive: true });
    cpSync(join(srcRoot, rel), dest);
  }
}

function runTests(work) {
  const pkg = JSON.parse(readFileSync(join(work, "package.json"), "utf8"));
  const m = pkg.scripts.test.match(/node --test ([^&]+?)(?:&&|$)/);
  const nodeTargets = (m ? m[1] : "test/installer.test.mjs test/pi-package.test.mjs").trim().split(/\s+/);
  execFileSync(process.execPath, ["--test", ...nodeTargets], { cwd: work, stdio: "inherit" });

  const pyArgs = ["-m", "unittest", "discover", "-s", "test", "-p", "*_test.py"];
  if (!runPy(pyArgs, work, "python3") && !runPy(pyArgs, work, "python")) {
    throw new Error("no working python found to run unittest");
  }
}

// Returns true on success, false if `cmd` is unavailable; rethrows real failures.
function runPy(args, work, cmd) {
  try {
    execFileSync(cmd, args, { cwd: work, stdio: "inherit" });
    return true;
  } catch (err) {
    const out = `${err.stdout ?? ""}${err.stderr ?? ""}`;
    // Windows ships python3/python stubs (status 9009) whose "Python was not found" lands in stderr.
    if (err.code === "ENOENT" || err.status === 9009 || /Python was not found/.test(out)) return false;
    console.error(out);
    throw err;
  }
}

function main() {
  const repoDir = process.env.GITHUB_WORKSPACE ?? process.cwd();
  process.chdir(repoDir);

  try {
    git(["remote", "get-url", "upstream"], { capture: true });
  } catch {
    git(["remote", "add", "upstream", UPSTREAM]);
  }
  git(["fetch", "upstream", "main", "--tags"]);
  git(["fetch", "origin", "pi-adapter"]);
  const upstreamHead = git(["rev-parse", "upstream/main"], { capture: true }).trim();

  let localAdapter = null;
  try {
    localAdapter = git(["rev-parse", ADAPTER_REF], { capture: true }).trim();
  } catch {
    log("no existing pi-adapter branch; will create one");
  }
  // The push below creates a new commit on top of upstream, so the branch sha never
  // equals upstreamHead. Match the upstream sha recorded in the rebuild commit subject.
  const builtFrom = `Rebuild pi-adapter from upstream ${upstreamHead.slice(0, 7)}`;
  if (localAdapter && git(["log", "-1", "--format=%s", ADAPTER_REF], { capture: true }).trim() === builtFrom) {
    log("pi-adapter already built from upstream", upstreamHead.slice(0, 7));
    return;
  }

  const work = "/tmp/kele-pi-build";
  const self = "/tmp/kele-pi-self";
  rmSync(work, { recursive: true, force: true });
  rmSync(self, { recursive: true, force: true });
  git(["worktree", "add", "--detach", work, upstreamHead]);
  try {
    extractFromAdapter(self);
    applyPiLayer(work, self);
    runTests(work);

    if (dryRun) {
      log("dry run: built and tested ok, not pushing");
      return;
    }

    git(["-C", work, "add", "-A"]);
    git(["-C", work, "config", "user.name", "github-actions[bot]"]);
    git(["-C", work, "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"]);
    git(["-C", work, "commit", "-m", `Rebuild pi-adapter from upstream ${upstreamHead.slice(0, 7)}`]);
    git(["-C", work, "push", "--force-with-lease=refs/heads/pi-adapter", "origin", "HEAD:refs/heads/pi-adapter"]);
    log("pushed pi-adapter at", upstreamHead.slice(0, 7));
  } finally {
    git(["worktree", "remove", "--force", work]);
    git(["worktree", "prune"]);
    rmSync(self, { recursive: true, force: true });
  }
}

try {
  main();
} catch (err) {
  console.error("[rebuild-pi-adapter] failed:", err.message);
  process.exit(1);
}
