---
name: kele
description: 用户输入 /kele 时才执行。先体检当前仓库，再按确认过的短清单推进需求、架构、安全、测试、运维或根索引。/kele 后面是新增功能时，必须先按本技能里的 grill-me 正文追问，确认后再写代码。平时不自动出现。
disable-model-invocation: true
---

# kele

只在用户输入 `/kele` 时执行。平时不出现。只记这一个入口。

对 AI 友好优先于对人类教条友好：强类型、编译器报错确定、训练语料密、没有隐式魔法。渐进式揭露：细则留在单独文档里，做到哪一步再打开哪一步。

## 开发任务先追问

这是硬规则。

用户是通过 `/kele` 进来的。后面的话如果已经看不到这四个字符，仍按进来时的那句话判断。

- 一句已有文案、修缺陷、重构、改名：不打开 grill-me 正文，不追问，从下面的体检继续，按这句话改。
- 只输入 `/kele`，后面没有开发任务：先不按 grill-me 出题，从下面的体检继续。之后如果确认要做的是新增尚未实现的功能或能力，写业务代码之前仍要打开 `scripts/grill-me-skill.md` 并得到确认。
- 新增尚未实现的功能或能力：写业务代码之前，必须先做完下面这件事。

新增功能的顺序：

1. 可以先做下面的体检，只为了不问代码里已经能查到的事实。
2. 打开本技能目录下的 `scripts/grill-me-skill.md`。本技能目录就是这份 SKILL.md 所在的目录。按那份正文追问，然后停下等用户。
3. 用户确认要做的和不做的之前，不写业务代码，也不给出实施清单。
4. 确认之后，只实现确认过的内容，再继续后面的清单。

不要调用独立安装的 grill-me，不要等它在 `/kele` 之后自己挂上来，也不要让用户改输入 `/grill-me`。`upstream.grill-me` 有没有路径，都不代替这个文件。文件打不开就停，说明缺少 `scripts/grill-me-skill.md`，仍然不写业务代码。

这一轮已经确认过：后面的需求步和架构步不要再问一遍。

## 先探测

在目标项目根目录执行：

```bash
python3 skills/kele/scripts/discover.py || python skills/kele/scripts/discover.py
```

当前目录不是本仓库时，改为执行本技能目录下的 `scripts/discover.py`，工作目录仍是目标项目。先 `python3`，退出码 127 再用 `python`。

读完 JSON 再往下。此时不要读 `references/`。`project` 区分空项目和老项目，`modules` 是六项已有或缺失，`upstream` 是本机上 grill-me、gstack、pstack 的路径。开发追问不读 `upstream.grill-me`，只读本技能里的 `scripts/grill-me-skill.md`。`pstack.map` 给出 poteto-mode、setup-pstack、architect、interrogate、create-verification-skill、maintain-verification-skill、tdd 的具体路径。

`frameworks` 里出现 Angular、Astro、Electron、Expo、Flutter、Next.js、Nuxt、React、React Native、Ray、Svelte、Vue、iOS、Android，或仓库里已有页面入口，视为含前端。纯后端和 CLI 没有这些。

### 决定跑哪些

结合体检和用户这句话。用户没加话也要判断。结果是完整 6 步、其中几步、或单步。

顺序固定：

1. 需求。对应「需求文档」。
2. 架构。对应「架构/Lint」。
3. 安全。对应「安全配置」。
4. 测试。对应「测试/验证」。
5. 运维。对应「部署运维」。
6. 索引。对应「根索引文件」。

没加话时：空项目跑齐 6 步；老项目只跑「缺失」的步。用户点了名，就以这句话为准。用户说某步不要，就去掉，后面的步骤继续。一步暂时做不了，也跳过并继续，不把整次停掉。

新增功能还没按本技能的 `scripts/grill-me-skill.md` 确认时，先不要出这张清单。其它情况先给出只要步骤名的清单，等用户确认。没确认不动文件。

## 做到哪步再读

一次只打开当前这一份。禁止把 `references/` 全部读进上下文。含前端且这一步会改页面时，再打开 `references/ui-ux.md`。纯后端和 CLI 不打开它。

1. 需求：读 `references/specs.md`。不要打开独立安装的 grill-me。这一步只问需求，最多 2 轮，合计不超过 10 个核心问题。每题先给推荐默认值，用户可以一键确认。问满就停，禁止再开一轮。第 1 轮必须包含「有哪些明确不做、要写进 docs/out-of-scope/ 的功能？」用户按默认值确认时，该题的推荐默认值也要写入 `docs/out-of-scope/`。本仓库不安装 `grilling`，避免它自己触发。开头的新增功能追问已经确认过的，不要在这一步重问；把确认结果按 `references/specs.md` 落盘。已有代码且这一步要补缺失的 `docs/specs/` 时，必须执行 `references/specs.md`「老项目」里的硬规则；当时没打开这份，就先打开这一处再落盘。
2. 架构：读 `references/architecture.md`。这次是新增尚未实现的功能或能力，而且开头的追问还没确认：先打开本技能的 `scripts/grill-me-skill.md`，确认前不写业务代码。一句已有文案、修缺陷、重构、改名，或只改文档、根索引、部署说明：不走开发追问。不要根据 `upstream.grill-me` 去调用独立技能，也不要让用户输入 `/grill-me`。它要交给 dune-init 时，再读与本技能同级的 `dune-init/SKILL.md`。仓库里的路径是 `skills/dune-init/SKILL.md`。没有正文就停在这一步并说明。
3. 安全：`gstack` 有路径就跑 `/guard` 和 `/cso`，没有就读 `references/security.md`。
4. 测试：读 `references/testing.md`。默认不跑 `interrogate`，也不并行拉起多个模型。只有用户这次明确要求审查时，才做一次单模型或轻量审查。超时、配额或任何失败立刻停止审查，用已经拿到的证据收尾。禁止挂起。
5. 运维：读 `references/ops.md`。
6. 索引：读 `references/progressive.md`。`AGENTS.md` 和 `CLAUDE.md` 只写仓库里真实存在的文件路径。没有这个文件就不写这一行。不写产品介绍。

上游路径是空的：告诉用户可以运行下面的命令，然后立刻用本地文档继续。不等安装完成。

```bash
python3 skills/kele/scripts/sync_upstream.py install || python skills/kele/scripts/sync_upstream.py install
```

工作区不干净，且这一步要改代码：先切新分支。

## 完成

清单里的每一步都达到它那份材料写明的完成标准。材料还没打开时也守住：

- `/kele` 后面是新增尚未实现的功能或能力：本技能里的 `scripts/grill-me-skill.md` 还没得到确认，就不写业务代码。一句已有文案、修缺陷、重构、改名不走这轮追问。确认的写入 `docs/specs/`，否决的连同理由写入 `docs/out-of-scope/`。
- 仓库文档只保留 `docs/specs/`、`docs/out-of-scope/`、`docs/adr/`、`docs/deployment-guide.md`，以及根目录的 `AGENTS.md` 和 `CLAUDE.md`。
- 不换老项目已经在用的栈。交给 dune-init 之后，动过的文件要能再解析，原来的构建仍通过。
- `.env` 不进 Git。`rm -rf`、`DROP TABLE`、`git reset --hard`、向 `main` 或 `master` 强推，没有用户明确同意就不执行。
- 没有真实运行输出或截图，测试步不算完成。禁止用宽松子串判断成功。失败的验证命令必须非零退出。
- `AGENTS.md` 和 `CLAUDE.md` 只追加已经存在的精确路径。

一步失败就撤回该步。已经完成的留下，然后停。跳过不是失败。

做完就停。不改清单以外的代码。
