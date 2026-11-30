# kele

平时不用管。需要搭项目或补缺口时，在对话里输入 `/kele`。

它不会自己出现。

## 安装

全家桶一条命令：

```bash
npx kele-ai
```

会先安装本仓库的 `kele` 和 `dune-init`，再询问要不要装推荐的轻量上游技能。不想中途回答时：

```bash
npx kele-ai --all
```

这只会安装 `grill-me`、`grill-with-docs`、`improve-codebase-architecture`，以及 pstack 里需要手动调用的 `poteto-mode`、`architect`、`interrogate`、`create-verification-skill`、`maintain-verification-skill`、`tdd`。不会安装 gstack，也不会跑它的 bun。

需要 gstack 的 `guard` 时：

```bash
npx kele-ai --with-gstack
```

这条同样不运行 gstack 的 setup，也不执行 bun install。

只装本仓库技能：

```bash
npx skills add kuidream/kele-ai-skills -g -a cursor claude-code --skill kele --skill dune-init
```

## 更新

```bash
npx kele-ai update
```

会把本仓库和已经装过的上游技能同步到最新版。

## 使用

在 Cursor 或 Claude Code 里输入 `/kele`。后面可以加一句人话，例如 `/kele 只补测试`，也可以不写。它先体检，给你一张短清单，你确认后才动手。
