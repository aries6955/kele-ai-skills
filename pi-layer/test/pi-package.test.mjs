import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import piPackage from "../pi/index.mjs";

const root = fileURLToPath(new URL("..", import.meta.url));

function createHarness() {
  const commands = new Map();
  const events = new Map();
  const sent = [];
  const notices = [];
  const pi = {
    registerCommand(name, options) {
      commands.set(name, options);
    },
    on(name, handler) {
      events.set(name, handler);
    },
    sendUserMessage(message, options) {
      sent.push({ message, options });
    },
  };
  piPackage(pi);
  return {
    commands,
    events,
    sent,
    notices,
    ctx: {
      isIdle: () => true,
      ui: {
        notify(message, level) {
          notices.push({ message, level });
        },
      },
    },
  };
}

test("Pi package manifest loads both skills and the adapter", () => {
  const manifest = JSON.parse(readFileSync(join(root, "package.json"), "utf8"));
  assert.ok(manifest.keywords.includes("pi-package"));
  assert.deepEqual(manifest.pi.extensions, ["./pi/index.mjs"]);
  assert.deepEqual(manifest.pi.skills, ["./skills/kele", "./skills/dune-init"]);
  for (const path of [...manifest.pi.extensions, ...manifest.pi.skills]) {
    assert.equal(existsSync(join(root, path)), true, path);
  }
  for (const path of ["skills/", "pi/", "CHANGELOG.md"]) {
    assert.ok(manifest.files.includes(path), path);
  }
});

test("Pi adapter is injected from session start, before any command", () => {
  const harness = createHarness();
  const prompt = harness.events.get("before_agent_start")({ systemPrompt: "base" });
  assert.match(prompt.systemPrompt, /Pi Agent/);
  assert.match(prompt.systemPrompt, /Pi 没有 Plan 模式/);
  assert.match(prompt.systemPrompt, /Pi 没有钩子系统/);
});

test("/kele forwards to the Pi skill command with expansion", async () => {
  const harness = createHarness();
  await harness.commands.get("kele").handler("只补测试", harness.ctx);
  assert.deepEqual(harness.sent[0], {
    message: "/skill:kele 只补测试",
    options: { expandPromptTemplates: true },
  });
  const prompt = harness.events.get("before_agent_start")({ systemPrompt: "base" });
  assert.match(prompt.systemPrompt, /Pi Agent/);
  assert.match(prompt.systemPrompt, /Pi 没有 Plan 模式/);
  assert.match(prompt.systemPrompt, /不创建 CLAUDE\.md/);
  assert.match(prompt.systemPrompt, /git pre-commit/);
});

test("Pi adapter overrides host hooks and keeps the sandbox prompt", () => {
  const harness = createHarness();
  harness.commands.get("kele").handler("", harness.ctx);
  const prompt = harness.events.get("before_agent_start")({
    systemPrompt: "base",
  });
  // Host hooks must not be configured in Pi.
  assert.match(prompt.systemPrompt, /Pi 没有钩子系统/);
  assert.match(prompt.systemPrompt, /git pre-commit/);
  // No other host rule files besides AGENTS.md.
  assert.match(prompt.systemPrompt, /GEMINI\.md/);
});

test("/dune-init uses the Pi adapter and /kele-stop clears it", async () => {
  const harness = createHarness();
  await harness.commands.get("dune-init").handler("", harness.ctx);
  assert.equal(harness.sent[0].message, "/skill:dune-init");
  assert.equal(harness.sent[0].options.expandPromptTemplates, true);
  await harness.commands.get("kele-stop").handler("", harness.ctx);
  assert.deepEqual(harness.notices[0], {
    message: "已停止 kele Pi 适配上下文",
    level: "info",
  });
  assert.equal(
    harness.events.get("before_agent_start")({ systemPrompt: "base" }),
    undefined,
  );
});

test("busy sessions queue the skill as a follow-up", async () => {
  const harness = createHarness();
  harness.ctx.isIdle = () => false;
  await harness.commands.get("kele").handler("", harness.ctx);
  assert.deepEqual(harness.sent[0], {
    message: "/skill:kele",
    options: { deliverAs: "followUp", expandPromptTemplates: true },
  });
});
