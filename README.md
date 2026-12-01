# kele

平时不用管。需要搭项目或补缺口时，在对话里输入 `/kele`。

`/kele` 不会自己出现。`dune-init` 只在被点名时执行。

新增一个还没有的功能时，会自动进入 `grill-me`，先追问再写代码。只改一句已有文案、占位提示或错别字时，不会进入 `grill-me`，也不会启动 `/kele`。

## 安装

一条命令装齐本仓库技能和精选上游：

```bash
npx kele-ai
```

会安装 `kele`、`dune-init` 和 `grill-me`。`grill-me` 会在新增功能时自动进入。其余技能仍要时才调用：`grill-with-docs`、`improve-codebase-architecture`、`poteto-mode`、`architect`、`interrogate`、`create-verification-skill`、`maintain-verification-skill`、`tdd`。

不安装 gstack，也不安装会自行触发的 `grilling`。

只装本仓库：

```bash
npx kele-ai --minimal
```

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

会把本仓库和已经装过的上游技能同步到最新版。已经装过 `grill-me` 时，会换成新增功能时自动进入的版本。

## 使用

在 Cursor 或 Claude Code 里输入 `/kele`。后面可以加一句人话，例如 `/kele 只补测试`，也可以不写。它先体检，给你一张短清单，你确认后才动手。

新增功能不用输入 `/kele`，会直接进入 `grill-me`。只改一句已有文案时直接改。
