# kele-skill

给用 Cursor 或 Claude Code 做项目的人用的技能包。

技能只有在你输入 `/技能名` 时才会运行。

对外入口是 `skills/kele/`。项目初始化是单独的技能 `skills/dune-init/`。这两个技能的正文还没写。

## 先安装

- [Python 3](https://www.python.org/downloads/)
- [Git](https://git-scm.com/downloads)
- 要装 gstack 时，再安装 [Bun](https://bun.sh)。Windows 上还需要 [Node.js](https://nodejs.org)

## 看当前项目缺什么

在项目文件夹里运行：

```bash
python <本仓库路径>/skills/kele/scripts/discover.py
```

会输出一份 JSON：空项目还是老项目、语言和框架、六块基础文件在不在，以及本机 Cursor / Claude Code 里有没有这些上游技能。

## 安装或更新上游技能

```bash
python <本仓库路径>/skills/kele/scripts/sync_upstream.py install
python <本仓库路径>/skills/kele/scripts/sync_upstream.py update
```

会处理：

- [mattpocock/skills](https://github.com/mattpocock/skills) 的 `grill-me`、`grill-with-docs`、`improve-codebase-architecture`，以及它们要调用的 `grilling`、`domain-modeling`、`codebase-design`
- [pstack](https://github.com/cursor/plugins/tree/main/pstack)。Claude Code 能自动装。Cursor 里请输入 `/add-plugin pstack`，然后输入 `/setup-pstack`
- [gstack](https://github.com/garrytan/gstack)

技能会复制到：

- Cursor：`~/.cursor/skills`
- Claude Code：`~/.claude/skills`

## 以后写技能

`skills/kele/SKILL.md` 和 `skills/dune-init/SKILL.md` 开头都要有 `disable-model-invocation: true`。这样只有输入 `/kele` 或 `/dune-init` 时才会运行。

## 目录

```text
skills/kele/scripts/discover.py
skills/kele/scripts/sync_upstream.py
skills/kele/references/
skills/dune-init/
```
