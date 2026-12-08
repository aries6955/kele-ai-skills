---
name: kele
description: 用户输入 /kele 时才执行。改文案、调样式、小修缺陷、改名直接改。Plan 模式或功能开发、重构规划只读 plan.md，获批前不改文件。梳理老项目需求、核对需求与代码冲突或清理旧需求文档与 plan.md 同一优先级，只独立执行 spec-audit.md，严禁进入需求、架构、安全、测试、运维、索引这 6 步。点名配置或升级 Hooks 护栏同样只独立执行 hooks-init.md。其它时候先体检，再按确认过的短清单推进。平时不自动出现。
disable-model-invocation: true
---

# kele

只在用户输入 `/kele` 时执行。平时不出现。只记这一个入口。

对 AI 友好优先于对人类教条友好：强类型、编译器报错确定、训练语料密、没有隐式魔法。渐进式揭露：细则留在单独文档里，做到哪一步再打开哪一步。

## 旁路

这是唯一旁路，放在体检之前。

`/kele` 后面的意图已经明确是改文案、调样式、小修缺陷、改名：不出题，不出步骤清单，直接改。动手时不读 `references/`。

当前是 Plan 模式，或这句话是在做功能开发、重构的规划：只读 `references/plan.md`。动手时不读其它 reference，不出步骤清单，获批前不改文件。这句话若是梳理老项目需求、核对需求与代码冲突或清理旧需求文档，走下一条。

用户要梳理老项目需求、核对需求与代码冲突或清理旧需求文档：与上面的 `references/plan.md` 同一优先级。一旦命中，只独立执行 `references/spec-audit.md`，不体检，不拉起全量初始化。严禁拉起需求、架构、安全、测试、运维、索引这 6 步全流程。

上面三条在改过代码或交出计划之后，收尾只额外打开 `references/sandbox-prompt.md`。除此之外不读别的 reference。

用户要给刚刚的任务、上一轮或当前对话里已经做过的事，单独生成给 grokbot 的测试提示词。例如 `/kele 帮我生成一下刚刚的任务给 grokbot 测试的提示词`。与上面几条同一优先级。一旦命中，只读 `references/sandbox-prompt.md` 并按它输出。不体检，不改文件，不出步骤清单。上一轮不必是 `/kele` 做的。严禁拉起需求、架构、安全、测试、运维、索引这 6 步全流程。

用户明确要求配置、初始化或升级 Hooks 护栏（例如 `/kele 配置 hooks`、`/kele 升级 hooks 护栏`）：与上面的 `references/plan.md`、`references/spec-audit.md` 同一优先级。一旦命中，只独立执行 `references/hooks-init.md`，不体检，不出步骤清单，严禁拉起需求、架构、安全、测试、运维、索引这 6 步全流程，做完红蓝演练就停。

上面都不是，才继续下面的体检。

## 先探测

在目标项目根目录执行：

```bash
python3 skills/kele/scripts/discover.py || python skills/kele/scripts/discover.py
```

当前目录不是本仓库时，改为执行本技能目录下的 `scripts/discover.py`，工作目录仍是目标项目。先 `python3`，退出码 127 再用 `python`。

读完 JSON 再往下。此时不要读 `references/`。`project` 区分空项目和老项目。`modules` 六项的值是「已有」「已有（待核对）」或「缺失」。安全或测试是「已有（待核对）」时不能跳过，要按对应 reference 核对底线。`ai_rules` 列出仓库里已有的各 AI 工具规则 md 文件，架构和梳理时按规则瘦身。`hooks` 列出仓库里已有的各宿主钩子配置，架构初始化时据此决定自动补配、询问补配或合并追加。`upstream.guard` 的 `cursor` 或 `claude` 有路径才跑 `/guard`。`upstream` 里还有 grill-with-docs、improve-codebase-architecture、pstack。`pstack.map` 给出 poteto-mode、architect、interrogate、create-verification-skill、maintain-verification-skill、tdd 的路径。

`frameworks` 里出现 Angular、Astro、Electron、Expo、Flutter、Next.js、Nuxt、React、React Native、Ray、Svelte、Vue，或仓库里已有 Web 页面入口，视为 Web 前端。iOS、Android、桌面壳和 CLI 不是 Web 前端。纯后端也不是。

### 决定跑哪些

结合体检和用户这句话。用户没加话也要判断。结果是完整 6 步、其中几步、或单步。

顺序固定：

1. 需求。对应「需求文档」。
2. 架构。对应「架构/Lint」。
3. 安全。对应「安全配置」。
4. 测试。对应「测试/验证」。
5. 运维。对应「部署运维」。
6. 索引。对应「根索引文件」。

命中 `references/plan.md`、`references/spec-audit.md`，或本轮只生成沙盒提示词时，这 6 步不启动。命中 `references/hooks-init.md` 独立旁路时，同样不启动这 6 步。

没加话时：空项目跑齐 6 步；老项目只跑「缺失」和「已有（待核对）」的步，「已有」跳过。用户点了名，就以这句话为准；用户要求对项目做架构或项目梳理时，包含「架构」步并清理仓库里已有的各 AI 工具规则 md 文件。用户说某步不要，就去掉，后面的步骤继续。一步暂时做不了，也跳过并继续，不把整次停掉。

先给出只要步骤名的清单，等用户确认。没确认不动文件。旁路已经直接改、只读计划、或已进入需求核对的，不再出这张清单。只生成沙盒提示词，或单独配置/升级 Hooks 护栏的，也不再出这张清单。

## 做到哪步再读

一次只打开当前这一份。禁止把 `references/` 全部读进上下文。Web 前端且这一步会改页面时，再打开 `references/ui-ux.md`。原生端和 CLI 不打开它。

1. 需求：读 `references/specs.md`。追问规则只在那一份。
2. 架构：读 `references/architecture.md`。若仓库已有各 AI 工具规则 md 文件，按其中原则立刻删掉看代码就能懂的技术栈介绍、目录结构说明和情绪化警告，只留代码看不出来的隐性信息。交给 dune-init 时，读本技能同级的 `../dune-init/SKILL.md`。空项目在定型与 dune-init 后自动衔接 `references/hooks-init.md`；老项目架构或梳理时不自动跑 `dune-init` 也不自行 `git init`，缺少 Hooks 护栏时先弹窗询问，未确认不写任何钩子文件，确认后再读。没有正文就停在这一步并说明。
3. 安全：`upstream.guard` 有路径就跑 `/guard`，没有就读 `references/security.md`。
4. 测试：读 `references/testing.md`。默认不跑 `interrogate`，也不并行拉起多个模型。只有用户这次明确要求审查时，才做一次单模型或轻量审查。超时、配额或任何失败立刻停止审查，用已经拿到的证据收尾。禁止挂起。
5. 运维：读 `references/ops.md`。
6. 索引：读 `references/progressive.md`。`AGENTS.md` 和 `CLAUDE.md` 只留代码看不出来的隐性信息和仓库里真实存在的文件路径，删掉技术栈介绍、目录结构说明和情绪化警告。没有这个文件就不写这一行。不写产品介绍。

上游路径是空的：告诉用户可以运行下面的命令，然后立刻用本地文档继续。不等安装完成。

```bash
python3 skills/kele/scripts/sync_upstream.py install || python skills/kele/scripts/sync_upstream.py install
```

工作区不干净，且这一步要改代码：先切新分支。

## 完成

清单里的每一步都达到它那份材料写明的完成标准。安全底线、真机校验和高危命令只按当前打开的那份 reference 执行。

kele 只新建或维护 `docs/specs/`、`docs/out-of-scope/`、`docs/adr/`、`docs/deployment-guide.md`，以及根目录的 `AGENTS.md` 和 `CLAUDE.md`；架构或梳理项目时，可清理仓库已有各 AI 工具规则 md 文件中的冗余内容（保留文件与代码看不出来的隐性信息）；初始化或配置 Hooks 护栏时，只合并追加当前实际使用宿主的钩子配置与脚本。严禁删除用户仓库原有的 `README.md` 或其它已有文档。

一步失败就撤回该步。已经完成的留下，然后停。跳过不是失败。

做完就停。不改清单以外的代码。旁路直接改的，改完也停。

本轮改过代码，或本轮交出了计划：这不是第 7 步。停之前只读 `references/sandbox-prompt.md`，按它在回复最末尾输出给 grokbot 的沙盒提示词。不装钩子。还在追问、清单没确认、计划没写出来、改动已全部撤回，或只核对了文档：不读这一份，也不输出。单独点名生成刚刚的任务的提示词时，不受这一句限制。
