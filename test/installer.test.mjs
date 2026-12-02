import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, mkdirSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import {
  GRILL_ME_URL,
  completionMessage,
  disableModelInvocation,
  helpText,
  installBakedGrillMe,
  normalizeGrillMe,
  readPackagedGrillMe,
  resolveGrillMeBody,
} from '../bin/cli.mjs';

const root = dirname(dirname(fileURLToPath(import.meta.url)));

const githubBody = `---
name: grill-me
description: "from github"
---
# grill-me
github body
`;

const packageBody = `---
name: grill-me
description: "from package"
disable-model-invocation: true
---
# grill-me
package body
`;

function tempHome() {
  return mkdtempSync(join(tmpdir(), 'kele-bake-'));
}

function writeKele(home, relativeRoot, stale) {
  const kele = join(home, relativeRoot, 'kele');
  mkdirSync(join(kele, 'scripts'), { recursive: true });
  writeFileSync(join(kele, 'SKILL.md'), '---\nname: kele\n---\n');
  writeFileSync(join(kele, 'scripts', 'grill-me-skill.md'), stale);
  return kele;
}

test('拉取成功后固化 GitHub 正文，不用安装包覆盖', async () => {
  const home = tempHome();
  try {
    const kele = writeKele(home, join('.cursor', 'skills'), 'stale package\n');
    const standalone = join(home, '.cursor', 'skills', 'grill-me', 'SKILL.md');
    mkdirSync(dirname(standalone), { recursive: true });
    writeFileSync(standalone, '---\nname: grill-me\ndescription: "old auto"\n---\n# grill-me\nold\n');
    const logs = [];
    const result = await installBakedGrillMe({
      home,
      env: {},
      fetchImpl: async (url) => {
        assert.equal(url, GRILL_ME_URL);
        return { ok: true, status: 200, text: async () => githubBody };
      },
      readPackaged() {
        throw new Error('拉取成功后不应读安装包');
      },
      log: (line) => logs.push(line),
    });
    assert.equal(result.source, 'github');
    const baked = readFileSync(join(kele, 'scripts', 'grill-me-skill.md'), 'utf8');
    assert.equal(baked, normalizeGrillMe(githubBody));
    assert.equal(baked.includes('disable-model-invocation'), false);
    assert.equal(baked.includes('stale package'), false);
    const retired = readFileSync(standalone, 'utf8');
    assert.match(retired, /^disable-model-invocation:\s*true\s*$/m);
    assert.match(retired, /github body/);
    assert.doesNotMatch(retired, /old auto|package body|stale package/);
    assert.equal(existsSync(join(home, '.claude', 'skills', 'grill-me')), false);
    assert.equal(existsSync(join(home, '.agents', 'skills', 'grill-me')), false);
    assert.ok(logs.some((line) => line.includes('来自 GitHub')));
    assert.equal(logs.some((line) => line.includes('安装包')), false);
  } finally {
    rmSync(home, { recursive: true, force: true });
  }
});

test('GitHub 拉取失败才改用安装包正文', async () => {
  const home = tempHome();
  try {
    const kele = writeKele(home, join('.cursor', 'skills'), 'github stale\n');
    const logs = [];
    const result = await installBakedGrillMe({
      home,
      env: {},
      fetchImpl: async () => ({ ok: false, status: 404, text: async () => 'not found page' }),
      readPackaged: () => normalizeGrillMe(packageBody),
      log: (line) => logs.push(line),
    });
    assert.equal(result.source, 'package');
    const baked = readFileSync(join(kele, 'scripts', 'grill-me-skill.md'), 'utf8');
    assert.equal(baked, normalizeGrillMe(packageBody));
    assert.equal(baked.includes('not found page'), false);
    assert.equal(baked.includes('github stale'), false);
    assert.ok(logs.some((line) => line.includes('已改用安装包里的正文')));
    assert.equal(logs.some((line) => line.includes('来自 GitHub')), false);
  } finally {
    rmSync(home, { recursive: true, force: true });
  }
});

test('拉取到的正文不合法时改用安装包', async () => {
  const home = tempHome();
  try {
    const kele = writeKele(home, join('.claude', 'skills'), 'previous\n');
    const result = await installBakedGrillMe({
      home,
      env: {},
      fetchImpl: async () => ({ ok: true, status: 200, text: async () => '<html>nope</html>' }),
      readPackaged: () => normalizeGrillMe(packageBody),
      log() {},
    });
    assert.equal(result.source, 'package');
    assert.match(result.reason, /frontmatter|名字/);
    assert.equal(readFileSync(join(kele, 'scripts', 'grill-me-skill.md'), 'utf8'), normalizeGrillMe(packageBody));
  } finally {
    rmSync(home, { recursive: true, force: true });
  }
});

test('网络失败时改用安装包，且不新建独立 grill-me', async () => {
  const home = tempHome();
  try {
    const kele = writeKele(home, join('.agents', 'skills'), 'previous\n');
    const result = await installBakedGrillMe({
      home,
      env: {},
      fetchImpl: async () => {
        throw new Error('offline');
      },
      readPackaged: () => normalizeGrillMe(packageBody),
      log() {},
    });
    assert.equal(result.source, 'package');
    assert.match(result.reason, /offline/);
    assert.equal(readFileSync(join(kele, 'scripts', 'grill-me-skill.md'), 'utf8'), normalizeGrillMe(packageBody));
    assert.equal(existsSync(join(home, '.cursor', 'skills', 'grill-me')), false);
    assert.equal(existsSync(join(home, '.agents', 'skills', 'grill-me')), false);
  } finally {
    rmSync(home, { recursive: true, force: true });
  }
});

test('同一份 kele 只固化一次', async () => {
  const home = tempHome();
  try {
    const agents = join(home, '.agents', 'skills');
    const cursor = join(home, '.cursor', 'skills');
    mkdirSync(join(agents, 'kele', 'scripts'), { recursive: true });
    mkdirSync(cursor, { recursive: true });
    writeFileSync(join(agents, 'kele', 'SKILL.md'), '---\nname: kele\n---\n');
    symlinkSync(join(agents, 'kele'), join(cursor, 'kele'));
    const result = await installBakedGrillMe({
      home,
      env: {},
      fetchImpl: async () => ({ ok: true, status: 200, text: async () => githubBody }),
      readPackaged() {
        throw new Error('拉取成功后不应读安装包');
      },
      log() {},
    });
    assert.equal(result.baked.length, 1);
    assert.equal(readFileSync(join(cursor, 'kele', 'scripts', 'grill-me-skill.md'), 'utf8'), normalizeGrillMe(githubBody));
    assert.equal(readFileSync(join(agents, 'kele', 'scripts', 'grill-me-skill.md'), 'utf8'), normalizeGrillMe(githubBody));
  } finally {
    rmSync(home, { recursive: true, force: true });
  }
});

test('独立副本补上关闭自动触发，已有标记不重复', () => {
  const once = disableModelInvocation(githubBody);
  assert.match(once, /^disable-model-invocation:\s*true\s*$/m);
  assert.match(once, /github body/);
  assert.equal(disableModelInvocation(once), once);
  assert.equal(disableModelInvocation(packageBody), normalizeGrillMe(packageBody));
});

test('帮助和完成提示不再说不输入 /kele 也会进入', () => {
  const help = helpText();
  const done = `${completionMessage('install')}\n${completionMessage('update')}`;
  for (const text of [help, done]) {
    assert.doesNotMatch(text, /会自动进入/);
    assert.doesNotMatch(text, /不用输入/);
    assert.match(text, /不输入 \/kele 不会进入 grill-me/);
  }
  assert.match(help, /kuidream\/kele-ai-skills/);
  assert.match(help, /只有拉取失败才用安装包里的副本/);
  assert.match(help, /修缺陷、重构、改名不会追问/);
  assert.equal(GRILL_ME_URL, 'https://raw.githubusercontent.com/kuidream/kele-ai-skills/main/skills/grill-me/SKILL.md');
});

test('仓库里的 grill-me 副本一致，并作为安装包兜底', () => {
  const packagedPath = join(root, 'skills', 'grill-me', 'SKILL.md');
  const bakedPath = join(root, 'skills', 'kele', 'scripts', 'grill-me-skill.md');
  const packaged = readFileSync(packagedPath, 'utf8');
  const baked = readFileSync(bakedPath, 'utf8');
  assert.equal(packaged, baked);
  assert.equal(readPackagedGrillMe(root), normalizeGrillMe(packaged));
  assert.match(packaged, /^disable-model-invocation:\s*true\s*$/m);
  assert.match(packaged, /按 grill-me 追问/);
  assert.match(packaged, /没有在执行 kele/);
  const manifest = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));
  assert.equal(manifest.version, '1.0.7');
  assert.ok(manifest.files.includes('skills/grill-me/SKILL.md'));
  assert.doesNotMatch(manifest.description, /会自动进入/);
});

test('技能正文把开发追问写成硬规则，并收掉独立自动触发', () => {
  const kele = readFileSync(join(root, 'skills', 'kele', 'SKILL.md'), 'utf8');
  const architecture = readFileSync(join(root, 'skills', 'kele', 'references', 'architecture.md'), 'utf8');
  const specs = readFileSync(join(root, 'skills', 'kele', 'references', 'specs.md'), 'utf8');
  const readme = readFileSync(join(root, 'README.md'), 'utf8');
  const cli = readFileSync(join(root, 'bin', 'cli.mjs'), 'utf8');
  const sync = readFileSync(join(root, 'skills', 'kele', 'scripts', 'sync_upstream.py'), 'utf8');
  assert.match(kele, /^disable-model-invocation:\s*true\s*$/m);
  assert.match(kele, /这是硬规则/);
  assert.match(kele, /scripts\/grill-me-skill\.md/);
  assert.match(kele, /用户确认要做的和不做的之前，不写业务代码/);
  assert.match(kele, /一句已有文案、修缺陷、重构、改名/);
  assert.match(kele, /不要调用独立安装的 grill-me/);
  assert.match(kele, /不要等它在 `\/kele` 之后自己挂上来/);
  assert.match(kele, /不要让用户改输入 `\/grill-me`/);
  assert.match(architecture, /这是硬规则/);
  assert.match(architecture, /一句已有文案、修缺陷、重构、改名/);
  assert.match(architecture, /不要改用更短的问题把这次开发放过去/);
  assert.match(specs, /不要打开独立安装的 grill-me/);
  assert.match(specs, /一句已有文案、修缺陷、重构、改名不补这一轮/);
  assert.match(readme, /不输入 `\/kele`、只说新增功能，不会进入 grill-me/);
  assert.match(readme, /只有拉取失败才用安装包里的副本/);
  for (const text of [kele, architecture, specs, readme, cli, sync]) {
    assert.doesNotMatch(text, /会自动进入/);
    assert.doesNotMatch(text, /不用输入/);
    assert.doesNotMatch(text, /可考虑使用 grill-me/);
    assert.doesNotMatch(text, /不能关闭自动触发/);
    assert.doesNotMatch(text, /Use when the user asks to add a feature/);
    assert.doesNotMatch(text, /用户要新增尚未实现的功能或能力时使用/);
    assert.doesNotMatch(text, /有路径就打开/);
    assert.doesNotMatch(text, /publishGrillMe/);
  }
});

test('resolveGrillMeBody 在成功时不读取安装包', async () => {
  const resolved = await resolveGrillMeBody({
    fetchImpl: async () => ({ ok: true, status: 200, text: async () => githubBody }),
    readPackaged() {
      throw new Error('拉取成功后不应读安装包');
    },
  });
  assert.equal(resolved.source, 'github');
  assert.equal(resolved.text, normalizeGrillMe(githubBody));
});
