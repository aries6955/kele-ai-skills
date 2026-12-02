# kele

平时不用管。需要搭项目或补缺口时，在对话里输入 `/kele`。

`/kele` 不会自己出现。`dune-init` 只在被点名时执行。不输入 `/kele`、只说新增功能，不会进入 grill-me。

`/kele` 后面是新增尚未实现的功能或能力时，kele 会先按已经固化在技能里的 grill-me 正文追问，确认后再写代码。一句已有文案、修缺陷、重构、改名不会走这轮追问。

## 安装

一条命令装齐本仓库技能和精选上游：

```bash
npx kele-ai
```

会安装 `kele`、`dune-init`。安装时先从 GitHub 仓库 `kuidream/kele-ai-skills` 拉取最新 grill-me 正文，写进已安装的 kele。只有拉取失败才用安装包里的副本。其余技能仍要时才调用：`grill-with-docs`、`improve-codebase-architecture`、`poteto-mode`、`architect`、`interrogate`、`create-verification-skill`、`maintain-verification-skill`、`tdd`。

不安装 gstack，也不安装会自行触发的 `grilling`。

只装本仓库：

```bash
npx kele-ai --minimal
```

这条仍会把 grill-me 正文固化进 kele，不装上面的上游技能。

需要 gstack 的 `guard` 时：

```bash
npx kele-ai --with-gstack
```

这条不运行 gstack 的 setup，也不执行 bun install。

`--all` 与不带参数的默认安装相同。

## 更新

```bash
npx kele-ai update
```

会把本仓库和已经装过的上游技能同步到最新版，并再次从 GitHub 拉取 grill-me 正文，固化进已安装的 kele。拉取失败才用安装包里的副本。本机如果还留着一份会自行启动的 grill-me，更新时关掉自行启动。之后只有输入 `/kele`，并且后面是新增功能，才会按这份正文追问。

## 使用

在 Cursor 或 Claude Code 里输入 `/kele`。后面可以加一句人话，例如 `/kele 只补测试`，也可以不写。它先体检，给你一张短清单，你确认后才动手。

`/kele` 后面是新增功能时，会先追问，确认后再写代码。只改一句已有文案、修缺陷、重构或改名时直接改。不输入 `/kele` 不会开始这套流程。
