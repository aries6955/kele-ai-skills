#!/usr/bin/env node
import { spawn } from 'node:child_process';
import process from 'node:process';

const args = process.argv.slice(2).filter((arg) => arg !== '--');
const help = args.includes('--help') || args.includes('-h');
const minimal = args.includes('--minimal');
const withGstack = args.includes('--with-gstack');
const command = args.find((arg) => !arg.startsWith('-')) ?? 'install';

const agents = ['-a', 'cursor', 'claude-code'];
const mattpocockSkills = ['grill-me', 'grill-with-docs', 'improve-codebase-architecture'];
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

function printHelp() {
  console.log(`用法：
  npx kele-ai                 安装本仓库技能，并装上精选的显式上游技能
  npx kele-ai --minimal       只安装本仓库的 kele 和 dune-init
  npx kele-ai --with-gstack   在默认安装之外再装 gstack 的 guard
  npx kele-ai --all           与默认安装相同
  npx kele-ai update          更新已安装的技能

默认会装：
  kele、dune-init
  grill-me、grill-with-docs、improve-codebase-architecture
  poteto-mode、architect、interrogate、create-verification-skill、maintain-verification-skill、tdd

不装 gstack，也不整包拉入会自动触发的上游技能。需要 guard 时再加 --with-gstack。`);
}

function done(kind) {
  const title = kind === 'update' ? '更新完成。' : '安装完成。';
  console.log(`${title}平时零打扰，在 Cursor 或 Claude Code 里直接输入 /kele 即可启动。`);
}

async function main() {
  if (help) {
    printHelp();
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

main().catch(() => process.exit(1));
