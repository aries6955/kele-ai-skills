import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { coreSkills, helpText, mattpocockSkills, packageVersion, pstackSkills, skillRoots } from '../bin/cli.mjs';

const root = fileURLToPath(new URL('..', import.meta.url));

function physicalLines(file) {
  const text = readFileSync(file, 'utf8');
  if (text === '') return 0;
  const parts = text.split(/\r?\n/);
  if (parts[parts.length - 1] === '') parts.pop();
  return parts.length;
}

test('技能根目录兼容 CLAUDE_CONFIG_DIR 和 .agents', () => {
  const home = join('C:', 'Users', 'me');
  const roots = skillRoots(home, { CLAUDE_CONFIG_DIR: join('D:', 'claude') });
  assert.deepEqual(roots, [
    join(home, '.cursor', 'skills'),
    join('D:', 'claude', 'skills'),
    join(home, '.agents', 'skills'),
  ]);
  const fallback = skillRoots(home, { CLAUDE_CONFIG_DIR: '  ' });
  assert.equal(fallback[1], join(home, '.claude', 'skills'));
});

test('帮助文本和安装清单一致', () => {
  const help = helpText();
  const sync = readFileSync(join(root, 'skills', 'kele', 'scripts', 'sync_upstream.py'), 'utf8');
  const readme = readFileSync(join(root, 'README.md'), 'utf8');
  for (const name of [...coreSkills, ...mattpocockSkills, ...pstackSkills]) {
    assert.match(help, new RegExp(name));
    assert.match(readme, new RegExp(name));
  }
  for (const name of [...mattpocockSkills, ...pstackSkills, 'guard']) {
    assert.match(sync, new RegExp(name));
  }
  assert.match(help, /--minimal/);
  assert.match(help, /只安装本仓库的 kele 和 dune-init/);
  assert.match(help, /--with-gstack/);
  assert.match(help, /不输入 \/kele 不会开始/);
  assert.match(help, /改文案、调样式、小修缺陷、改名直接改/);
  assert.match(readme, /默认会装/);
  assert.match(readme, /--minimal/);
  assert.match(readme, /Plan 模式/);
  assert.match(readme, /回答驱动追问法蒸馏自 Matt Pocock 的 `grill-me`/);
  assert.match(readme, /https:\/\/www\.youtube\.com\/@%E5%8F%AF%E4%B9%90AI/);
  assert.doesNotMatch(help, /会自动进入/);
  assert.doesNotMatch(help, /不用输入/);
  assert.doesNotMatch(help, /setup-pstack/);
  assert.doesNotMatch(help, /\/cso/);
  assert.doesNotMatch(help, /grill-me-skill/);
  assert.doesNotMatch(sync, /GRILL_ME_URL/);
  assert.doesNotMatch(sync, /grill-me/);
  assert.doesNotMatch(pstackSkills.join('\n'), /setup-pstack/);
});

test('入口只保留旁路和 plan，引用不超行数', () => {
  const kele = readFileSync(join(root, 'skills', 'kele', 'SKILL.md'), 'utf8');
  const architecture = readFileSync(join(root, 'skills', 'kele', 'references', 'architecture.md'), 'utf8');
  const specs = readFileSync(join(root, 'skills', 'kele', 'references', 'specs.md'), 'utf8');
  const security = readFileSync(join(root, 'skills', 'kele', 'references', 'security.md'), 'utf8');
  const testing = readFileSync(join(root, 'skills', 'kele', 'references', 'testing.md'), 'utf8');
  const plan = readFileSync(join(root, 'skills', 'kele', 'references', 'plan.md'), 'utf8');
  const discover = readFileSync(join(root, 'skills', 'kele', 'scripts', 'discover.py'), 'utf8');
  assert.match(kele, /^disable-model-invocation:\s*true\s*$/m);
  assert.match(kele, /改文案、调样式、小修缺陷、改名/);
  assert.match(kele, /不出题，不出步骤清单，直接改/);
  assert.match(kele, /references\/plan\.md/);
  assert.match(kele, /\.\.\/dune-init\/SKILL\.md/);
  assert.match(kele, /严禁删除用户仓库原有的 `README\.md`/);
  assert.match(kele, /已有（待核对）/);
  assert.doesNotMatch(kele, /grill-me-skill/);
  assert.doesNotMatch(kele, /\/cso/);
  assert.doesNotMatch(kele, /setup-pstack/);
  assert.doesNotMatch(kele, /skills\/dune-init\/SKILL\.md/);
  assert.doesNotMatch(architecture, /grill-me/);
  assert.match(architecture, /Docker Compose/);
  assert.match(architecture, /纯本地脚本和 CLI 不配部署/);
  assert.match(architecture, /\.\.\/dune-init\/SKILL\.md/);
  assert.match(specs, /不超过 10 个核心问题/);
  assert.match(specs, /docs\/out-of-scope\//);
  assert.match(specs, /写明原因/);
  assert.doesNotMatch(specs, /grill-me/);
  assert.match(security, /127\.0\.0\.1/);
  assert.match(security, /0\.0\.0\.0:\$PORT/);
  assert.match(security, /\/guard/);
  assert.doesNotMatch(security, /\/cso/);
  assert.doesNotMatch(testing, /curl -sf/);
  assert.match(testing, /201/);
  assert.match(testing, /退出码 0/);
  assert.match(plan, /## 文档更新迭代与冲突解决/);
  assert.match(plan, /必须置于全计划最末尾/);
  assert.match(plan, /经核对现有文档无冲突旧句/);
  assert.match(plan, /临时补丁/);
  assert.match(plan, /获批之前不改任何文件/);
  assert.doesNotMatch(discover, /grill-me/);
  assert.doesNotMatch(discover, /setup-pstack/);
  assert.doesNotMatch(discover, /_is_gstack/);
  assert.match(discover, /已有（待核对）/);
  assert.match(discover, /CLAUDE_CONFIG_DIR/);
  assert.equal(existsSync(join(root, 'skills', 'grill-me', 'SKILL.md')), false);
  assert.equal(existsSync(join(root, 'skills', 'kele', 'scripts', 'grill-me-skill.md')), false);
  assert.ok(physicalLines(join(root, 'skills', 'kele', 'SKILL.md')) <= 150);
  const references = readdirSync(join(root, 'skills', 'kele', 'references')).filter((name) => name.endsWith('.md'));
  assert.ok(references.includes('plan.md'));
  for (const name of references) {
    assert.ok(physicalLines(join(root, 'skills', 'kele', 'references', name)) <= 80, name);
  }
  const manifest = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));
  assert.equal(manifest.version, '1.3.3');
  assert.equal(manifest.files.includes('skills/grill-me/SKILL.md'), false);
  assert.match(manifest.scripts.test, /python3/);
  assert.match(manifest.scripts.test, /\|\| python /);
  assert.doesNotMatch(manifest.description, /会自动进入/);
});

test('代码改造或计划收尾要交 grokbot 沙盒提示词，不装钩子', () => {
  const kele = readFileSync(join(root, 'skills', 'kele', 'SKILL.md'), 'utf8');
  const plan = readFileSync(join(root, 'skills', 'kele', 'references', 'plan.md'), 'utf8');
  const audit = readFileSync(join(root, 'skills', 'kele', 'references', 'spec-audit.md'), 'utf8');
  const readme = readFileSync(join(root, 'README.md'), 'utf8');
  const sandboxPath = join(root, 'skills', 'kele', 'references', 'sandbox-prompt.md');
  assert.equal(existsSync(sandboxPath), true);
  assert.ok(physicalLines(sandboxPath) <= 80);
  const sandbox = readFileSync(sandboxPath, 'utf8');
  assert.match(kele, /references\/sandbox-prompt\.md/);
  assert.match(kele, /这不是第 7 步/);
  assert.match(kele, /不装钩子/);
  assert.match(kele, /改动已全部撤回/);
  assert.match(kele, /\/kele 帮我生成一下刚刚的任务给 grokbot 测试的提示词/);
  assert.match(kele, /上一轮不必是 `\/kele` 做的/);
  assert.match(kele, /一旦命中，只读 `references\/sandbox-prompt\.md` 并按它输出。不体检，不改文件，不出步骤清单/);
  const standaloneAt = kele.indexOf('帮我生成一下刚刚的任务给 grokbot 测试的提示词');
  const probeAt = kele.indexOf('## 先探测');
  assert.ok(standaloneAt !== -1 && probeAt !== -1 && standaloneAt < probeAt);
  assert.match(plan, /references\/sandbox-prompt\.md/);
  assert.match(plan, /不属于计划正文/);
  assert.match(audit, /references\/sandbox-prompt\.md/);
  assert.match(audit, /只改了文档、没有计划，不输出/);
  assert.match(sandbox, /不要安装钩子/);
  assert.match(sandbox, /上一轮可以不是 `\/kele`/);
  assert.match(sandbox, /不编造，说明没有可写的任务/);
  assert.match(readme, /\/kele 帮我生成一下刚刚的任务给 grokbot 测试的提示词/);
  assert.match(sandbox, /你自己的云端电脑上开一个新的独立沙盒目录/);
  assert.match(sandbox, /这是 grokbot 的云端电脑，不是提出任务的用户的电脑/);
  assert.doesNotMatch(sandbox, /请在本机开一个新的独立沙盒目录/);
  assert.match(sandbox, /全新隔离的纯沙盒环境/);
  assert.match(sandbox, /全程模拟真人/);
  assert.match(sandbox, /黑盒验收/);
  assert.match(sandbox, /结论来自你看到的现象/);
  assert.match(sandbox, /不要自己编一个/);
  assert.match(sandbox, /按计划实施后再测/);
  assert.match(sandbox, /少用「必须」「禁止」「严格」/);
  assert.match(sandbox, /入口由你判断/);
  assert.match(sandbox, /不要预设成某一种固定入口，也不要为某类发布方式单开写法/);
  assert.doesNotMatch(sandbox, /不要默认克隆 GitHub/);
  assert.doesNotMatch(sandbox, /包在 npm 上/);
  assert.match(sandbox, /真人实操体检报告/);
  assert.match(sandbox, /有没有啰嗦、误触发、卡死、覆盖老代码或漏掉环节/);
  assert.doesNotMatch(sandbox, /不要打开仓库/);
  assert.doesNotMatch(sandbox, /不符即停/);
  assert.doesNotMatch(sandbox, /严禁/);
  const promptHeadings = [...sandbox.matchAll(/^## .+$/gm)].map((match) => match[0]);
  assert.deepEqual(promptHeadings, [
    '## 角色与红线',
    '## 入口与前置',
    '## 怎么验收',
    '## 收尾',
    '## 真人实操体检报告',
  ]);
  assert.match(readme, /可复制给 grokbot/);
  const headings = [...plan.matchAll(/^## .+$/gm)].map((match) => match[0]);
  assert.equal(headings[headings.length - 1], '## 文档更新迭代与冲突解决');
});

test('老项目需求核对只加载 spec-audit，不拉起全量初始化', () => {
  const kele = readFileSync(join(root, 'skills', 'kele', 'SKILL.md'), 'utf8');
  const readme = readFileSync(join(root, 'README.md'), 'utf8');
  const auditPath = join(root, 'skills', 'kele', 'references', 'spec-audit.md');
  assert.equal(existsSync(auditPath), true);
  const audit = readFileSync(auditPath, 'utf8');
  assert.ok(physicalLines(auditPath) <= 80);
  assert.ok(physicalLines(join(root, 'skills', 'kele', 'SKILL.md')) <= 150);
  const probeAt = kele.indexOf('## 先探测');
  const routeAt = kele.indexOf('references/spec-audit.md');
  assert.ok(routeAt !== -1 && probeAt !== -1 && routeAt < probeAt);
  assert.match(kele, /与上面的 `references\/plan\.md` 同一优先级/);
  assert.match(kele, /一旦命中，只独立执行 `references\/spec-audit\.md`/);
  assert.match(kele, /严禁拉起需求、架构、安全、测试、运维、索引这 6 步全流程/);
  assert.match(kele, /命中 `references\/plan\.md`、`references\/spec-audit\.md`，或本轮只生成沙盒提示词时，这 6 步不启动/);
  assert.match(kele, /这句话若是梳理老项目需求、核对需求与代码冲突或清理旧需求文档，走下一条/);
  assert.match(kele, /已进入需求核对的，不再出这张清单/);
  assert.match(
    readme,
    /`\/kele 梳理老项目需求`、`\/kele 核对需求与代码冲突` 或 `\/kele 清理旧需求文档`：只核对需求与代码的差异并落文档，不拉起全量初始化。/,
  );
  assert.match(audit, /文档路径:行号/);
  assert.match(audit, /代码路径:行号/);
  assert.match(audit, /文档与代码冲突/);
  assert.match(audit, /幽灵需求/);
  assert.match(audit, /野生功能/);
  assert.match(audit, /以代码为准（更新文档）/);
  assert.match(audit, /以需求为准（代码有错，需修复）/);
  assert.match(audit, /废弃砍掉（记入 `docs\/out-of-scope\/`）/);
  assert.match(audit, /docs\/specs\//);
  assert.match(audit, /严禁直接修改业务代码/);
  assert.match(audit, /references\/plan\.md/);
  assert.match(audit, /机械级代码修复计划/);
  assert.match(audit, /获批之前不改业务代码/);
  assert.match(audit, /不拉起全量初始化/);
  assert.match(audit, /推荐默认值单独判断/);
  assert.match(audit, /不按差异类别预设默认项/);
  assert.match(audit, /即使还没有 `docs\/specs\/` 目录，也直接核对/);
  assert.match(audit, /`README\.md`、`docs\/\*\*\/\*\.md`、规则文件/);
  assert.match(audit, /交互弹窗逐项裁决/);
  assert.doesNotMatch(audit, /默认 [ABC]/);
  assert.doesNotMatch(audit, /grill-me/);
  const specs = readFileSync(join(root, 'skills', 'kele', 'references', 'specs.md'), 'utf8');
  const plan = readFileSync(join(root, 'skills', 'kele', 'references', 'plan.md'), 'utf8');
  const askRule = /必须优先调用当前宿主的交互式提问工具：Cursor 的 `AskQuestion`、Claude Code 的 `AskUserQuestion`、Gemini CLI 的 `ask_user`、Antigravity 的交互提问面板/;
  for (const text of [specs, plan, audit]) {
    assert.match(text, askRule);
    assert.match(text, /弹出可点选的选项卡片，第一项标注推荐默认/);
    assert.match(text, /严禁只输出大段纯文本让用户打字回复/);
    assert.match(text, /仅在无这些工具的纯命令行或无界面环境，才降级为纯文本提问/);
    assert.doesNotMatch(text, /按默认值/);
    assert.doesNotMatch(text, /回复确认即可/);
    assert.doesNotMatch(text, /用户可以按推荐确认/);
  }
});

test('架构和梳理项目时必须瘦身各 AI 工具规则 md 文件', () => {
  const kele = readFileSync(join(root, 'skills', 'kele', 'SKILL.md'), 'utf8');
  const architecture = readFileSync(join(root, 'skills', 'kele', 'references', 'architecture.md'), 'utf8');
  const progressive = readFileSync(join(root, 'skills', 'kele', 'references', 'progressive.md'), 'utf8');
  const plan = readFileSync(join(root, 'skills', 'kele', 'references', 'plan.md'), 'utf8');
  const readme = readFileSync(join(root, 'README.md'), 'utf8');
  assert.ok(physicalLines(join(root, 'skills', 'kele', 'SKILL.md')) <= 150);
  assert.ok(physicalLines(join(root, 'skills', 'kele', 'references', 'architecture.md')) <= 80);
  assert.ok(physicalLines(join(root, 'skills', 'kele', 'references', 'progressive.md')) <= 80);
  assert.ok(physicalLines(join(root, 'skills', 'kele', 'references', 'plan.md')) <= 80);
  assert.match(kele, /`ai_rules`/);
  assert.match(kele, /各 AI 工具规则 md 文件/);
  assert.match(kele, /技术栈介绍、目录结构说明和情绪化警告/);
  assert.match(kele, /代码看不出来的隐性信息/);
  assert.match(architecture, /## 清理 AI 规则文件/);
  assert.match(architecture, /立刻删掉/);
  assert.match(architecture, /技术栈介绍、目录结构说明/);
  assert.match(architecture, /情绪化的「求你别乱改」类警告/);
  assert.match(architecture, /必须留下/);
  assert.match(architecture, /遗留外部接口/);
  assert.match(architecture, /外部 API \/ SDK 说明/);
  assert.match(architecture, /不动 `README\.md` 和业务文档/);
  assert.match(progressive, /立刻删掉/);
  assert.match(progressive, /必须留下/);
  assert.match(progressive, /技术栈介绍、目录结构说明/);
  assert.match(progressive, /情绪化的「求你别乱改」类警告/);
  assert.match(progressive, /遗留外部接口/);
  assert.match(progressive, /外部 API \/ SDK 说明/);
  assert.doesNotMatch(progressive, /不删已有段落/);
  assert.match(plan, /需瘦身的已有 AI 工具规则文件/);
  assert.match(plan, /代码看不出来的隐性信息/);
  assert.match(readme, /各 AI 工具规则 md 文件/);
  assert.match(readme, /遗留外部接口/);
});

test('Hooks 护栏初始化按 3 档触发且符合宿主协议与行数约束', () => {
  const kele = readFileSync(join(root, 'skills', 'kele', 'SKILL.md'), 'utf8');
  const architecture = readFileSync(join(root, 'skills', 'kele', 'references', 'architecture.md'), 'utf8');
  const readme = readFileSync(join(root, 'README.md'), 'utf8');
  const hooksPath = join(root, 'skills', 'kele', 'references', 'hooks-init.md');
  assert.equal(existsSync(hooksPath), true);
  assert.ok(physicalLines(hooksPath) <= 80);
  assert.ok(physicalLines(join(root, 'skills', 'kele', 'SKILL.md')) <= 150);
  assert.ok(physicalLines(join(root, 'skills', 'kele', 'references', 'architecture.md')) <= 80);
  const hooks = readFileSync(hooksPath, 'utf8');
  const probeAt = kele.indexOf('## 先探测');
  const hooksBypassAt = kele.indexOf('references/hooks-init.md');
  assert.ok(hooksBypassAt !== -1 && probeAt !== -1 && hooksBypassAt < probeAt);
  assert.match(kele, /\/kele 配置 hooks/);
  assert.match(kele, /只独立执行 `references\/hooks-init\.md`/);
  assert.match(kele, /命中 `references\/hooks-init\.md` 独立旁路时，同样不启动这 6 步/);
  assert.match(kele, /`hooks`/);
  assert.match(kele, /空项目在定型与 dune-init 后自动衔接 `references\/hooks-init\.md`/);
  assert.match(kele, /老项目架构或梳理时不自动跑 `dune-init` 也不自行 `git init`/);
  assert.match(architecture, /\*\*空项目初始化\*\*：先按本技能同级的 `\.\.\/dune-init\/SKILL\.md`/);
  assert.match(architecture, /完成后自动读 `references\/hooks-init\.md`/);
  assert.match(architecture, /严禁在询问用户前自动调用 `dune-init`、执行 `git init` 或写入任何钩子文件/);
  assert.match(architecture, /用户选跳过或不补配则立刻结束，项目目录内不得新增任何钩子配置或脚本/);
  assert.match(readme, /\/kele 配置 hooks/);
  assert.match(hooks, /画皮目录/);
  assert.match(hooks, /骨架目录/);
  assert.match(hooks, /严禁强依赖 `jq`/);
  assert.match(hooks, /不强依赖 `chmod \+x`/);
  assert.match(hooks, /严禁覆盖或删除既有条目/);
  assert.match(hooks, /两层最小脚本/);
  assert.match(hooks, /loop_count > 0/);
  assert.match(hooks, /stop_hook_active/);
  assert.match(hooks, /不配置或修改 `git pre-commit`，不修改 `core\.hooksPath`，不执行 `git init`，严禁触碰当前项目目录以外的任何父仓库 `\.git`/);
  assert.match(hooks, /\{"followup_message":"\.\.\."\}/);
  assert.match(hooks, /\{"decision":"block","reason":"\.\.\."\}/);
  assert.match(hooks, /\.agents\/hooks\.json/);
  assert.match(hooks, /write_file\|edit_file/);
  assert.match(hooks, /\{"decision":"continue","reason":"\.\.\."\}/);
  assert.match(hooks, /continuationActive/);
  const dune = readFileSync(join(root, 'skills', 'dune-init', 'SKILL.md'), 'utf8');
  assert.match(dune, /--hook cursor\|claude\|codex\|copilot\|gemini\|antigravity/);
  assert.match(dune, /\.agents\/hooks\.json/);
  assert.match(dune, /\{"decision":"continue","reason":"\.\.\."\}/);
  assert.match(dune, /Antigravity 不是 Gemini CLI/);
  assert.match(hooks, /禁止输出 `continue: false`/);
  assert.match(hooks, /Hooks 不做事前高危命令拦截（交给宿主原生审批），也不做任何密钥、私钥、凭据或 `\.env` 检查/);
  assert.match(hooks, /必须排除钩子脚本自身目录/);
  assert.match(hooks, /生成的钩子脚本本身不写注释/);
  assert.match(hooks, /干净基线实测/);
  assert.match(hooks, /强制红蓝演练/);
  assert.match(hooks, /撤回本次新增的钩子配置与脚本/);
  assert.doesNotMatch(hooks, /提交兜底/);
  assert.doesNotMatch(hooks, /pre-commit 硬兜底/);
  assert.doesNotMatch(hooks, /事前命令锁/);
  assert.doesNotMatch(hooks, /事前安全锁/);
  assert.doesNotMatch(hooks, /failClosed/);
  assert.doesNotMatch(hooks, /拦截读写 `\.env`/);
  assert.doesNotMatch(hooks, /SSH\/云凭据/);
  assert.doesNotMatch(hooks, /疑似硬编码密钥/);
  assert.doesNotMatch(hooks, /疑似密钥/);
  assert.match(
    hooks,
    /必须优先调用当前宿主的交互式提问工具：Cursor 的 `AskQuestion`、Claude Code 的 `AskUserQuestion`、Gemini CLI 的 `ask_user`、Antigravity 的交互提问面板/,
  );
  assert.match(hooks, /弹出可点选的选项卡片，第一项标注推荐默认/);
  assert.match(hooks, /严禁只输出大段纯文本让用户打字回复/);
  assert.match(hooks, /仅在无这些工具的纯命令行或无界面环境，才降级为纯文本提问/);
  assert.doesNotMatch(hooks, /按默认值/);
  assert.doesNotMatch(hooks, /回复确认即可/);
  assert.doesNotMatch(hooks, /用户可以按推荐确认/);
});

test('CLI 支持 --version 和 -v 直接打印版本号而不触发安装', () => {
  const cliPath = join(root, 'bin', 'cli.mjs');
  const expected = packageVersion();
  const longOut = execFileSync(process.execPath, [cliPath, '--version'], { encoding: 'utf8' }).trim();
  const shortOut = execFileSync(process.execPath, [cliPath, '-v'], { encoding: 'utf8' }).trim();
  assert.equal(longOut, expected);
  assert.equal(shortOut, expected);
  assert.match(helpText(), /--version/);
});
