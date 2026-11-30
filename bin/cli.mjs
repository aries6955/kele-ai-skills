#!/usr/bin/env node
import { spawn } from 'node:child_process';
import readline from 'node:readline/promises';
import process from 'node:process';

const args = process.argv.slice(2).filter((arg) => arg !== '--');
const auto = args.includes('--all');
const command = args.find((arg) => !arg.startsWith('-')) ?? 'install';

const agents = ['-a', 'cursor', '-a', 'claude-code'];

function runSkills(skillsArgs) {
  const useShell = process.platform === 'win32';
  const commandArgs = ['--yes', 'skills', ...skillsArgs].map((arg) => {
    if (useShell && arg === '*') return '"*"';
    return arg;
  });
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

async function installUpstream() {
  const steps = [
    [
      'add',
      'mattpocock/skills',
      '-g',
      '-y',
      ...agents,
      '--skill',
      'grill-me',
      '--skill',
      'grill-with-docs',
      '--skill',
      'improve-codebase-architecture',
      '--skill',
      'grilling',
      '--skill',
      'domain-modeling',
      '--skill',
      'codebase-design',
    ],
    [
      'add',
      'https://github.com/cursor/plugins/tree/main/pstack',
      '-g',
      '-y',
      ...agents,
      '--skill',
      '*',
    ],
    ['add', 'garrytan/gstack', '-g', '-y', ...agents, '--skill', '*'],
  ];
  for (const step of steps) {
    const code = await runSkills(step);
    if (code !== 0) process.exit(code);
  }
}

async function askUpstream() {
  console.log('是否一并安装推荐的上游技能？');
  console.log('grill-me、grill-with-docs、improve-codebase-architecture');
  console.log('以及它们要调用的 grilling、domain-modeling、codebase-design');
  console.log('pstack');
  console.log('gstack');
  if (!process.stdin.isTTY) {
    console.log('当前没有交互终端，已跳过上游。要一起安装请运行：npx kele-ai --all');
    return false;
  }
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  const answer = (await rl.question('输入 y 安装，直接回车跳过：')).trim().toLowerCase();
  rl.close();
  return answer === 'y' || answer === 'yes' || answer === '是';
}

function done(kind) {
  const title = kind === 'update' ? '更新完成。' : '安装完成。';
  console.log(`${title}平时零打扰，在 Cursor 或 Claude Code 里直接输入 /kele 即可启动。`);
}

async function main() {
  if (command === 'update') {
    const code = await runSkills(['update', '-g', '-y']);
    if (code !== 0) process.exit(code);
    done('update');
    return;
  }
  if (command !== 'install') {
    console.error('用法：npx kele-ai [install] [--all] | npx kele-ai update');
    process.exit(1);
  }
  await installRepo();
  if (auto || (await askUpstream())) await installUpstream();
  done('install');
}

main().catch(() => process.exit(1));
