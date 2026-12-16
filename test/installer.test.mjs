import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { coreSkills, helpText, mattpocockSkills, packageVersion, pstackSkills, skillRoots } from '../bin/cli.mjs';

const root = fileURLToPath(new URL('..', import.meta.url));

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

test('CLI 支持 --version 和 -v 直接打印版本号而不触发安装', () => {
  const cliPath = join(root, 'bin', 'cli.mjs');
  const expected = packageVersion();
  const longOut = execFileSync(process.execPath, [cliPath, '--version'], { encoding: 'utf8' }).trim();
  const shortOut = execFileSync(process.execPath, [cliPath, '-v'], { encoding: 'utf8' }).trim();
  assert.equal(longOut, expected);
  assert.equal(shortOut, expected);
  assert.match(helpText(), /--version/);
});
