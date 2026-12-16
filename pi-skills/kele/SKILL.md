---
name: kele
description: 用户输入 /kele 时才执行。改文案、调样式、小修缺陷、改名直接改。用户说先给方案、别改文件、做规划时只读 plan.md，获批前不改文件。梳理老项目需求、核对需求与代码冲突或清理旧需求文档只独立执行 spec-audit.md，严禁进入需求、架构、安全、测试、运维、索引这 6 步。其它时候先体检，再按确认过的短清单推进。平时不自动出现。
disable-model-invocation: true
---

# kele

只在用户输入 `/kele` 时执行。平时不出现。只记这一个入口。

对 AI 友好优先于对人类教条友好：强类型、编译器报错确定、训练语料密、没有隐式魔法。渐进式揭露：细则留在单独文档里，做到哪一步再打开哪一步。

## 旁路

这是唯一旁路，放在体检之前。

`/kele` 后面的意图已经明确是改文案、调样式、小修缺陷、改名：不出题，不出步骤清单，直接改。动手时不读 `references/`。

用户说「先给方案」「别改文件」「只做规划」，或这句是在做功能开发、重构的规划：只读 `references/plan.md`。动手时不读其它 reference，不出步骤清单，获批前不改文件。

用户要梳理老项目需求、核对需求与代码冲突或清理旧需求文档：与上面的 `references/plan.md` 同一优先级。一旦命中，只独立执行 `references/spec-audit.md`，不体检，不拉起全量初始化。严禁拉起需求、架构、安全、测试、运维、索引这 6 步全流程。

上面两条在改过代码或交出计划之后，收尾只额外打开 `references/sandbox-prompt.md`。除此之外不读别的 reference。

用户要给刚刚的任务、上一轮或当前对话里已经做过的事，单独生成给 grokbot 的测试提示词。例如 `/kele 帮我生成一下刚刚的任务给 grokbot 测试的提示词`。与上面几条同一优先级。一旦命中，只读 `references/sandbox-prompt.md` 并按它输出。不体检，不改文件，不出步骤清单。上一轮不必是 `/kele` 做的。严禁拉起需求、架构、安全、测试、运维、索引这 6 步全流程。

上面都不是，才继续下面的体检。

## 先探测

在目标项目根目录执行：

```bash
python3 skills/kele/scripts/discover.py || python skills/kele/scripts/discover.py
```

当前目录不是本仓库时，改为执行本技能目录下的 `scripts/discover.py`，工作目录仍是目标项目。先 `python3`，退出码 127 再用 `python`。

Pi 没有 Cursor/Claude 的宿主钩子，`discover.py` 的 `hooks` 在 Pi 下通常为空。`upstream`、`pstack` 在用户跑过 `sync_upstream.py install` 之前为空，装好后 `upstream` 各项的 `pi` 键会有路径，`pstack.map.pi` 会给出 pstack 六件套的路径。读完 JSON 后按本地 `references/` 推进，不要求上游，也不等安装。`project` 区分空项目和老项目。`modules` 六项的值是「已有」「已有（待核对）」或「缺失」。安全或测试是「已有（待核对）」时不能跳过，要按对应 reference 核对底线。`ai_rules` 列出仓库里已有的各 AI 工具规则 md 文件，架构和梳理时按规则瘦身。`frameworks` 里出现 Angular、Astro、Electron、Expo、Flutter、Next.js、Nuxt、React、React Native、Ray、Svelte、Vue，或仓库里已有 Web 页面入口，视为 Web 前端。iOS、Android、桌面壳和 CLI 不是 Web 前端。纯后端也不是。

### 决定跑哪些

结合体检和用户这句话。用户没加话也要判断。结果是完整 6 步、其中几步、或单步。

顺序固定：

1. 需求。对应「需求文档」。
2. 架构。对应「架构/Lint」。
3. 安全。对应「安全配置」。
4. 测试。对应「测试/验证」。
5. 运维。对应「部署运维」。
6. 索引。对应「根索引文件」。

命中 `references/plan.md`、`references/spec-audit.md`，或本轮只生成沙盒提示词时，这 6 步不启动。

没加话时：空项目跑齐 6 步；老项目只跑「缺失」和「已有（待核对）」的步，「已有」跳过。用户点了名，就以这句话为准；用户要求对项目做架构或项目梳理时，包含「架构」步并清理仓库里已有的各 AI 工具规则 md 文件。用户说某步不要，就去掉，后面的步骤继续。一步暂时做不了，也跳过并继续，不把整次停掉。

先给出只要步骤名的清单，等用户确认。没确认不动文件。旁路已经直接改、只读计划、或已进入需求核对的，不再出这张清单。只生成沙盒提示词的，也不再出这张清单。

## 做到哪步再读

一次只打开当前这一份。禁止把 `references/` 全部读进上下文。Web 前端且这一步会改页面时，再打开 `references/ui-ux.md`。原生端和 CLI 不打开它。

1. 需求：读 `references/specs.md`。追问规则只在那一份。
2. 架构：读 `references/architecture.md`。若仓库已有各 AI 工具规则 md 文件，按其中原则立刻删掉看代码就能懂的技术栈介绍、目录结构说明和情绪化警告，只留代码看不出来的隐性信息。交给 dune-init 时，读本技能同级的 `../dune-init/SKILL.md`。没有正文就停在这一步并说明。
3. 安全：读 `references/security.md`。`upstream.guard.pi` 有路径就跑 `/skill:guard`，没有就只执行该份的本地硬约束。
4. 测试：读 `references/testing.md`。默认不跑 `interrogate`；`pstack.map.pi` 有路径且用户没要求审查时，可以跑 `/skill:create-verification-skill` 补验证脚本；用户这次明确要求审查时，只做一次单模型或轻量审查，任何失败立刻停止。
5. 运维：读 `references/ops.md`。
6. 索引：读 `references/progressive.md`。`AGENTS.md` 只留代码看不出来的隐性信息和仓库里真实存在的文件路径，删掉技术栈介绍、目录结构说明和情绪化警告。没有这个文件就不写这一行。不写产品介绍。不创建 CLAUDE.md、GEMINI.md、.cursorrules 等其它宿主规则文件。

上游路径是空的：告诉用户可以运行下面的命令装齐精选上游技能，装完新开对话即用；不等待安装完成，本地文档继续推进。

```bash
python3 skills/kele/scripts/sync_upstream.py install || python skills/kele/scripts/sync_upstream.py install
```

其余上游技能（grill-with-docs、improve-codebase-architecture、poteto-mode、architect、tdd、maintain-verification-skill）不自动串入步骤。用户点名或任务需要时，按 `upstream` 和 `pstack.map.pi` 的路径用 `/skill:<名字>` 调用。

工作区不干净，且这一步要改代码：先切新分支。

## 完成

清单里的每一步都达到它那份材料写明的完成标准。安全底线、真机校验和高危命令只按当前打开的那份 reference 执行。

kele 只新建或维护 `docs/specs/`、`docs/out-of-scope/`、`docs/adr/`、`docs/deployment-guide.md`，以及根目录的 `AGENTS.md`；架构或梳理项目时，可清理仓库已有各 AI 工具规则 md 文件中的冗余内容（保留文件与代码看不出来的隐性信息）。严禁删除用户仓库原有的 `README.md` 或其它已有文档。

一步失败就撤回该步。已经完成的留下，然后停。跳过不是失败。

做完就停。不改清单以外的代码。旁路直接改的，改完也停。

本轮改过代码，或本轮交出了计划：这不是第 7 步。停之前只读 `references/sandbox-prompt.md`，按它在回复最末尾输出给 grokbot 的沙盒提示词。不装钩子。还在追问、清单没确认、计划没写出来、改动已全部撤回，或只核对了文档：不读这一份，也不输出。单独点名生成刚刚的任务的提示词时，不受这一句限制。
