# kele

平时不用管。需要搭项目或补缺口时，在对话里输入 `/kele`。

它不会自己出现。

## 安装

先装好 [Python 3](https://www.python.org/downloads/) 和 [Git](https://git-scm.com/downloads)。要连 gstack 一起装，再装 [Bun](https://bun.sh)。Windows 上还要 [Node.js](https://nodejs.org)。

在本仓库文件夹里执行：

```bash
python skills/kele/scripts/sync_upstream.py install
```

这条命令把 `kele` 装进 Cursor 和 Claude Code，并拉取上游技能。装好后新开一个对话。

Cursor 里要用 pstack，再输入 `/add-plugin pstack`，然后输入 `/setup-pstack`。

## 更新

```bash
python skills/kele/scripts/sync_upstream.py update
```

## 使用

在项目里输入 `/kele`。后面可以加一句人话，例如 `/kele 只补测试`，也可以不写。它先体检，给你一张短清单，你确认后才动手。
