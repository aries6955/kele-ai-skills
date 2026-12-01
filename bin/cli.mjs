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

function skillFlags(names) {
  return names.flatMap((name) => ['--skill', name]);
}

function runSkills(skillsArgs) {
  if (skillsArgs[0] === 'add') {
    console.log('若下方出现 skills.sh 的 Snyk 权限提示，属 Skill 含本地脚本的标准提醒，不会中断安装，全部源码开源透明。这不是安装失败，也不用先处理，等它自动跑完即可');
  }
  const useShell = process.platform === 'win32';
  const commandArgs = ['--yes', 'skills', ...skillsArgs];
  return new Promise((resolve, reject) => {
    const child = spawn(useShell ? 'npx.cmd' : 'npx', commandArgs, {
      stdio: 'inherit',
      shell: useShell,
    });
    child.on('error', () => {
      console.error('无法运行 npx。请先安装 Node.js。');
      reject(new Error('npx'));
    });
    child.on('exit', (code) => resolve(code ?? 1));
  });
}

function grillMeRoots() {
  const home = homedir();
  return [join(home, '.cursor', 'skills'), join(home, '.claude', 'skills'), join(home, '.agents', 'skills')];
}

export function readGrillMeSkill() {
  const text = readFileSync(join(packageRoot, 'skills', 'grill-me', 'SKILL.md'), 'utf8');
  if (!text.startsWith('---\n')) {
    throw new Error('grill-me 缺少 frontmatter');
  }
  const end = text.indexOf('\n---\n', 3);
  if (end === -1) {
    throw new Error('grill-me frontmatter 没有结束');
  }
  const front = text.slice(0, end);
  if (/^disable-model-invocation:/m.test(front)) {
    throw new Error('grill-me 不能关闭自动触发');
  }
  if (!/^name:\s*grill-me\s*$/m.test(front)) {
    throw new Error('grill-me 名字不对');
  }
  return text.endsWith('\n') ? text : `${text}\n`;
}

export function grillMeInstalled() {
  return grillMeRoots().some((root) => existsSync(join(root, 'grill-me', 'SKILL.md')));
}

export function publishGrillMe() {
  const text = readGrillMeSkill();
  const written = [];
  for (const root of grillMeRoots()) {
    const destDir = join(root, 'grill-me');
    mkdirSync(destDir, { recursive: true });
    const dest = join(destDir, 'SKILL.md');
    writeFileSync(dest, text);
    written.push(dest);
    console.log(`已写入 grill-me -> ${dest}`);
  }
  return written;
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

async function registerGrillMe() {
  return runSkills([
    'add',
    'kuidream/kele-ai-skills',
    '-g',
    '-y',
    ...agents,
    '--skill',
    'grill-me',
  ]);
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

function printHelp() {
  console.log(`用法：
  npx kele-ai                 安装本仓库技能，并装上精选上游技能
  npx kele-ai --minimal       只安装本仓库的 kele 和 dune-init
  npx kele-ai --with-gstack   在默认安装之外再装 gstack 的 guard
  npx kele-ai --all           与默认安装相同
  npx kele-ai update          更新已安装的技能

默认会装：
  kele、dune-init
  grill-me（新增功能时自动进入；只改已有文案不会）
  grill-with-docs、improve-codebase-architecture
  poteto-mode、architect、interrogate、create-verification-skill、maintain-verification-skill、tdd

不装 gstack，也不安装 grilling。kele 只在输入 /kele 时运行，dune-init 只在被点名时运行。需要 guard 时再加 --with-gstack。`);
}

function done(kind, grillMe) {
  const title = kind === 'update' ? '更新完成。' : '安装完成。';
  const tail = grillMe ? '新增功能会自动进入 grill-me，只改已有文案不会。' : '';
  console.log(`${title}输入 /kele 才会跑完整清单。${tail}`.trim());
}

async function installAutoGrillMe() {
  const registered = await registerGrillMe();
  publishGrillMe();
  if (registered !== 0) {
    console.log('GitHub 上的 grill-me 没有登记成功，已写入安装包里的正文。');
  }
}

async function main() {
  if (help) {
    printHelp();
    return;
  }
  if (command === 'update') {
    const hadGrillMe = grillMeInstalled();
    const code = await runSkills(['update', '-g', '-y']);
    if (code !== 0) process.exit(code);
    if (hadGrillMe) await installAutoGrillMe();
    done('update', hadGrillMe);
    return;
  }
  if (command !== 'install') {
    printHelp();
    process.exit(1);
  }
  await installRepo();
  if (!minimal) {
    await installUpstream(withGstack);
    await installAutoGrillMe();
  }
  done('install', !minimal);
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
