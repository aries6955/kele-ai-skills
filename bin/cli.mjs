#!/usr/bin/env node
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import process from 'node:process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const args = process.argv.slice(2).filter((arg) => arg !== '--');
const help = args.includes('--help') || args.includes('-h');
const minimal = args.includes('--minimal');
const withGstack = args.includes('--with-gstack');
const command = args.find((arg) => !arg.startsWith('-')) ?? 'install';

const agents = ['-a', 'cursor', 'claude-code'];
const mattpocockSkills = ['grill-with-docs', 'improve-codebase-architecture'];
const packageRoot = dirname(dirname(fileURLToPath(import.meta.url)));
const pstackSkills = [
  'poteto-mode',
  'architect',
  'interrogate',
  'create-verification-skill',
  'maintain-verification-skill',
  'tdd',
];

export const GRILL_ME_URL = 'https://raw.githubusercontent.com/kuidream/kele-ai-skills/main/skills/grill-me/SKILL.md';

function skillFlags(names) {
  return names.flatMap((name) => ['--skill', name]);
}

function runSkills(skillsArgs) {
  if (skillsArgs[0] === 'add') {
    console.log('若下方出现 skills.sh 的 Snyk 权限提示，属 Skill 含本地脚本的标准提醒，不会中断安装，全部源码开源透明。这不是安装失败，也不用先处理，等它自动跑完即可');
  }
  const useShell = process.platform === 'win32';
  const commandArgs = ['--yes', 'skills', ...skillsArgs];
  return new Promise((resolvePromise, reject) => {
    const child = spawn(useShell ? 'npx.cmd' : 'npx', commandArgs, {
      stdio: 'inherit',
      shell: useShell,
    });
    child.on('error', () => {
      console.error('无法运行 npx。请先安装 Node.js。');
      reject(new Error('npx'));
    });
    child.on('exit', (code) => resolvePromise(code ?? 1));
  });
}

export function skillRoots(home = homedir(), env = process.env) {
  const claudeBase = env.CLAUDE_CONFIG_DIR?.trim() || join(home, '.claude');
  return [join(home, '.cursor', 'skills'), join(claudeBase, 'skills'), join(home, '.agents', 'skills')];
}

export function normalizeGrillMe(text) {
  if (typeof text !== 'string' || text.trim() === '') {
    throw new Error('grill-me 正文为空');
  }
  let body = text.replace(/^\uFEFF/, '').replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  if (!body.endsWith('\n')) body += '\n';
  if (!body.startsWith('---\n')) {
    throw new Error('grill-me 缺少 frontmatter');
  }
  const end = body.indexOf('\n---\n', 3);
  if (end === -1) {
    throw new Error('grill-me frontmatter 没有结束');
  }
  const front = body.slice(0, end);
  if (!/^name:\s*grill-me\s*$/m.test(front)) {
    throw new Error('grill-me 名字不对');
  }
  return body;
}

export function readPackagedGrillMe(root = packageRoot) {
  const text = normalizeGrillMe(readFileSync(join(root, 'skills', 'grill-me', 'SKILL.md'), 'utf8'));
  const end = text.indexOf('\n---\n', 3);
  if (!/^disable-model-invocation:\s*true\s*$/m.test(text.slice(0, end))) {
    throw new Error('安装包里的 grill-me 必须关闭自动触发');
  }
  return text;
}

export async function fetchGrillMeText(fetchImpl = globalThis.fetch, url = GRILL_ME_URL) {
  let response;
  try {
    response = await fetchImpl(url, {
      signal: AbortSignal.timeout(10_000),
      headers: { 'user-agent': 'kele-ai', accept: 'text/plain, text/markdown, */*' },
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    throw new Error(`拉取 grill-me 失败：${message}`);
  }
  if (!response || response.ok !== true) {
    const status = response ? response.status : '无响应';
    throw new Error(`拉取 grill-me 失败：${status}`);
  }
  return normalizeGrillMe(await response.text());
}

export async function resolveGrillMeBody({
  fetchImpl = globalThis.fetch,
  readPackaged = () => readPackagedGrillMe(),
} = {}) {
  try {
    const text = await fetchGrillMeText(fetchImpl);
    return { text, source: 'github' };
  } catch (error) {
    return {
      text: readPackaged(),
      source: 'package',
      reason: error instanceof Error ? error.message : String(error),
    };
  }
}

function uniquePaths(paths) {
  const seen = new Set();
  const unique = [];
  for (const path of paths) {
    let key = path;
    try {
      key = realpathSync(path);
    } catch {
      key = path;
    }
    if (seen.has(key)) continue;
    seen.add(key);
    unique.push(path);
  }
  return unique;
}

export function installedKeleDirs(roots) {
  return uniquePaths(roots.map((root) => join(root, 'kele'))).filter((dir) => existsSync(join(dir, 'SKILL.md')));
}

export function installedStandaloneGrillMe(roots) {
  return uniquePaths(roots.map((root) => join(root, 'grill-me', 'SKILL.md'))).filter((file) => existsSync(file));
}

export function bakeGrillMe(text, keleDirs) {
  const written = [];
  for (const dir of keleDirs) {
    const dest = join(dir, 'scripts', 'grill-me-skill.md');
    mkdirSync(dirname(dest), { recursive: true });
    writeFileSync(dest, text);
    written.push(dest);
  }
  return written;
}

export function disableModelInvocation(text) {
  const normalized = normalizeGrillMe(text);
  const end = normalized.indexOf('\n---\n', 3);
  let front = normalized.slice(0, end);
  if (/^disable-model-invocation:\s*true\s*$/m.test(front)) return normalized;
  if (/^disable-model-invocation:.*$/m.test(front)) {
    front = front.replace(/^disable-model-invocation:.*$/m, 'disable-model-invocation: true');
    return `${front}${normalized.slice(end)}`;
  }
  return `${front}\ndisable-model-invocation: true${normalized.slice(end)}`;
}

export function retireStandaloneGrillMe(text, files) {
  const disabled = disableModelInvocation(text);
  for (const file of files) writeFileSync(file, disabled);
  return files;
}

export async function installBakedGrillMe(options = {}) {
  const home = options.home ?? homedir();
  const env = options.env ?? (options.home ? {} : process.env);
  const roots = options.roots ?? skillRoots(home, env);
  const log = options.log ?? console.log;
  const resolved = await resolveGrillMeBody({
    fetchImpl: options.fetchImpl,
    readPackaged: options.readPackaged,
  });
  const keleDirs = installedKeleDirs(roots);
  const baked = bakeGrillMe(resolved.text, keleDirs);
  for (const dest of baked) log(`已固化 grill-me -> ${dest}`);
  if (keleDirs.length === 0) log('没有找到已安装的 kele，grill-me 正文没有写入技能目录。');
  if (resolved.source === 'github') log('grill-me 正文来自 GitHub。');
  else log('GitHub 上的 grill-me 没有拉取成功，已改用安装包里的正文。');
  const standalone = installedStandaloneGrillMe(roots);
  retireStandaloneGrillMe(resolved.text, standalone);
  for (const file of standalone) log(`已关闭 grill-me 自动触发 -> ${file}`);
  return { ...resolved, baked, standalone };
}

async function installRepo() {
  const code = await runSkills([
    'add',
    'kuidream/kele-ai-skills',
    '-g',
    '-y',
    ...agents,
    '--skill',
    'kele',
    '--skill',
    'dune-init',
  ]);
  if (code !== 0) process.exit(code);
}

async function installUpstream(includeGstack) {
  const steps = [
    ['add', 'mattpocock/skills', '-g', '-y', ...agents, ...skillFlags(mattpocockSkills)],
    [
      'add',
      'https://github.com/cursor/plugins/tree/main/pstack',
      '-g',
      '-y',
      ...agents,
      ...skillFlags(pstackSkills),
    ],
  ];
  if (includeGstack) {
    steps.push(['add', 'garrytan/gstack', '-g', '-y', ...agents, '--skill', 'guard']);
  }
  for (const step of steps) {
    const code = await runSkills(step);
    if (code !== 0) process.exit(code);
  }
}

export function helpText() {
  return `用法：
  npx kele-ai                 安装本仓库技能，并装上精选上游技能
  npx kele-ai --minimal       只安装本仓库的 kele 和 dune-init，仍会把 grill-me 固化进 kele
  npx kele-ai --with-gstack   在默认安装之外再装 gstack 的 guard
  npx kele-ai --all           与默认安装相同
  npx kele-ai update          更新已安装的技能

默认会装：
  kele、dune-init
  grill-with-docs、improve-codebase-architecture
  poteto-mode、architect、interrogate、create-verification-skill、maintain-verification-skill、tdd

安装和更新都会先从 GitHub 仓库 kuidream/kele-ai-skills 拉取最新 grill-me 正文，写进已安装的 kele。只有拉取失败才用安装包里的副本。

不装 gstack，也不安装 grilling。kele 只在输入 /kele 时运行。/kele 后面是新增功能时，会先按这份正文追问，确认后再写代码。一句已有文案、修缺陷、重构、改名不会追问。不输入 /kele 不会进入 grill-me。dune-init 只在被点名时运行。需要 guard 时再加 --with-gstack。`;
}

function printHelp() {
  console.log(helpText());
}

export function completionMessage(kind) {
  const title = kind === 'update' ? '更新完成。' : '安装完成。';
  return `${title}输入 /kele 才会运行。/kele 后面是新增功能时，会先按已固化的 grill-me 追问。不输入 /kele 不会进入 grill-me。`;
}

function done(kind) {
  console.log(completionMessage(kind));
}

async function main() {
  if (help) {
    printHelp();
    return;
  }
  if (command === 'update') {
    const code = await runSkills(['update', '-g', '-y']);
    if (code !== 0) process.exit(code);
    await installBakedGrillMe();
    done('update');
    return;
  }
  if (command !== 'install') {
    printHelp();
    process.exit(1);
  }
  await installRepo();
  if (!minimal) await installUpstream(withGstack);
  await installBakedGrillMe();
  done('install');
}

function isDirectRun() {
  const entry = process.argv[1];
  if (!entry) return false;
  try {
    return realpathSync(entry) === realpathSync(fileURLToPath(import.meta.url));
  } catch {
    return pathToFileURL(resolve(entry)).href === import.meta.url;
  }
}

if (isDirectRun()) {
  main().catch(() => process.exit(1));
}
