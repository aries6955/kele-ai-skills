# kele

平时不用管。需要搭项目或补缺口时，在对话里输入 `/kele`。

它不会自己出现。

## 安装

一条命令装齐本仓库技能和精选上游：

```bash
npx kele-ai
```

会安装 `kele`、`dune-init`，以及这些需要时才调用的上游技能：`grill-me`、`grill-with-docs`、`improve-codebase-architecture`、`poteto-mode`、`architect`、`interrogate`、`create-verification-skill`、`maintain-verification-skill`、`tdd`。

不安装 gstack，也不整包拉入会自动触发的上游技能。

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

会把本仓库和已经装过的上游技能同步到最新版。

## 使用

在 Cursor 或 Claude Code 里输入 `/kele`。后面可以加一句人话，例如 `/kele 只补测试`，也可以不写。它先体检，给你一张短清单，你确认后才动手。
