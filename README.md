# kele

平时不用管。需要搭项目或补缺口时，在对话里输入 `/kele`。

`/kele` 不会自己出现。`dune-init` 只在被点名时执行。不输入 `/kele` 不会开始这套流程。

`/kele` 后面是改文案、调样式、小修缺陷、改名：直接改，不出题，也不出步骤清单。

在 Plan 模式里输入 `/kele <需求>`，只给出一份机械可执行的改造计划，获批前不改文件。功能开发或重构规划同样只走这份计划。

## 安装

一条命令装齐本仓库技能和精选上游：

```bash
npx kele-ai
```

默认会装 `kele`、`dune-init`，以及 `grill-with-docs`、`improve-codebase-architecture`、`poteto-mode`、`architect`、`interrogate`、`create-verification-skill`、`maintain-verification-skill`、`tdd`。

不安装 gstack，也不安装会自行触发的 `grilling`。

只装本仓库的 `kele` 和 `dune-init`：

```bash
npx kele-ai --minimal
```

需要 gstack 的 `guard` 时：

```bash
npx kele-ai --with-gstack
```

这条不运行 gstack 的 setup，也不执行 bun install。

`--all` 与不带参数的默认安装相同。

## Pi Agent 安装

本仓库同时是一个 Pi package. 安装后 Pi 会直接加载 `kele` 和 `dune-init`, 并注册 `/kele`, `/dune-init`, `/kele-stop`.

```bash
pi install git:github.com/aries6955/kele-ai-skills@pi-adapter
```

本地开发安装:

```bash
pi install /path/to/kele-ai-skills
```

Pi 下输入 `/kele` 或 `/skill:kele` 都可以. `/dune-init` 与 `/skill:dune-init` 同理. Pi extension 会注入 Pi 专属规则: 无 Plan 模式, 只使用 `AGENTS.md`, 不运行 Cursor/Claude guard hooks, 不使用其它 Agent 的结束钩子.

更新 Pi package:

```bash
pi update --extensions
```

也可以和 Pi 一起更新:

```bash
pi update --all
```

Git 安装不要固定到 tag 或 commit, 否则不会跟随分支更新.

## 更新

```bash
npx kele-ai update
```

会把本仓库和已经装过的上游技能同步到最新版。

## 使用

在 Cursor 或 Claude Code 里输入 `/kele`。后面可以加一句人话，例如 `/kele 只补测试`，也可以不写。它先体检，给你一张短清单，你确认后才动手。

`/kele 梳理老项目需求`、`/kele 核对需求与代码冲突` 或 `/kele 清理旧需求文档`：只核对需求与代码的差异并落文档，不拉起全量初始化。

对项目进行架构和梳理时，会瘦身仓库里已有的各 AI 工具规则 md 文件：立刻删掉扫一眼代码就能看懂的技术栈介绍、目录结构说明和情绪化警告，只留下代码本身看不出来的隐性信息（如遗留外部接口、外部 API / SDK 说明）与真实文件路径。

`/kele 配置 hooks` 或 `/kele 升级 hooks 护栏`：只独立配置或升级当前宿主的 Hooks 护栏并完成红蓝演练，不拉起全量初始化。空项目初始化会在架构定型后自动衔接；老项目做架构或梳理时若缺护栏，会先弹窗询问确认后再装。

Plan 模式下输入 `/kele <需求>`，得到覆盖受影响层级的改造蓝图。微小改动直接改。

代码改造或改造计划做完后，回复末尾附一段可复制给 grokbot 的纯沙盒真人测试提示词。只核对文档、还没改代码也还没交出计划时不附。

没有用 `/kele` 写代码时，也可以事后输入 `/kele 帮我生成一下刚刚的任务给 grokbot 测试的提示词`。它只根据当前对话生成提示词，不重新改造。

## 教程

从公开渠道搜到这个技能后，可以看作者的使用教程：[可乐AI](https://www.youtube.com/@%E5%8F%AF%E4%B9%90AI)。

## 致谢

回答驱动追问法蒸馏自 Matt Pocock 的 `grill-me`。
