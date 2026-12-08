#!/usr/bin/env node
import { spawn } from 'node:child_process';
import { readFileSync, realpathSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';
import process from 'node:process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const args = process.argv.slice(2).filter((arg) => arg !== '--');
const help = args.includes('--help') || args.includes('-h');
const showVersion = args.includes('--version') || args.includes('-v');
const minimal = args.includes('--minimal');
const withGstack = args.includes('--with-gstack');
const command = args.find((arg) => !arg.startsWith('-')) ?? 'install';

const agents = ['-a', 'cursor', 'claude-code'];
export const coreSkills = ['kele', 'dune-init'];
export const mattpocockSkills = ['grill-with-docs', 'improve-codebase-architecture'];
export const pstackSkills = [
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

async function installRepo() {
  const code = await runSkills([
    'add',
    'kuidream/kele-ai-skills',
    '-g',
    '-y',
    ...agents,
    ...skillFlags(coreSkills),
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

export function packageVersion() {
  const pkgPath = new URL('../package.json', import.meta.url);
  return JSON.parse(readFileSync(pkgPath, 'utf8')).version;
}

export function helpText() {
  const upstream = [...mattpocockSkills, ...pstackSkills].join('、');
  return `用法：
  npx kele-ai                 安装本仓库技能，并装上精选上游技能
  npx kele-ai --minimal       只安装本仓库的 kele 和 dune-init
  npx kele-ai --with-gstack   在默认安装之外再装 gstack 的 guard
  npx kele-ai --all           与默认安装相同
  npx kele-ai update          更新已安装的技能
  npx kele-ai --version       查看当前版本号

默认会装：
  kele、dune-init
  ${upstream}

不装 gstack，也不安装 grilling。需要 guard 时再加 --with-gstack。这条不运行 gstack 的 setup，也不执行 bun install。

kele 只在输入 /kele 时运行。改文案、调样式、小修缺陷、改名直接改，不出题。Plan 模式或功能开发、重构规划只出改造计划，获批前不改文件。不输入 /kele 不会开始这套流程。dune-init 只在被点名时运行。`;
}

function printHelp() {
  console.log(helpText());
}

export function completionMessage(kind) {
  const title = kind === 'update' ? '更新完成。' : '安装完成。';
  return `${title}输入 /kele 才会运行。微小改动直接改。Plan 模式只出改造计划。`;
}

function done(kind) {
  console.log(completionMessage(kind));
}

async function main() {
  if (help) {
    printHelp();
    return;
  }
  if (showVersion) {
    console.log(packageVersion());
    return;
  }
  if (command === 'update') {
    const code = await runSkills(['update', '-g', '-y']);
    if (code !== 0) process.exit(code);
    done('update');
    return;
  }
  if (command !== 'install') {
    printHelp();
    process.exit(1);
  }
  await installRepo();
  if (!minimal) await installUpstream(withGstack);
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
