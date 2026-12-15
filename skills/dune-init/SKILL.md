---
name: dune-init
description: 用户点名 dune-init 时才执行。初始化时用官方语法器按区间删掉注释和单独成句的说明字符串，并留下写明改法的检查。同一检查只接到当前实际使用的 Agent 结束钩子上，再加 git pre-commit，不为没用到的 Agent 补钩子。结束钩子只追问本轮新出现的注释，同一条只一次，不用没被 gitignore 排除的存量文件反复追问。空项目或新建后端接入 1 个官方 Lint；老项目默认只列出存量命中，用户要求清零时才按模块分批改。
disable-model-invocation: true
---

# dune-init

只在用户明确叫 `dune-init` 时执行。做完就停，不顺手改业务。

日常开发中，不要为了通过检查而放宽或修改已有 Lint 规则。只有用户再次叫 dune-init 追加规则时，才改规则文件。

两种调用：

- 初始化：源码里不再有注释。空项目或新建后端同时打开高危 API 和目录边界。
- 加规则：用户用一句话指出反复写错的坑，把它写进现有 Lint。

完成只看两件事：动过的文件能被原来的语法器再解析一次，项目原来的构建仍然通过。做不到就撤回这一步。

## 动手前

工作区不干净就先切新分支。先跑通项目已经在用的构建。构建本来就失败就停，把失败告诉用户。

已有 Lint 和目录保持原样，只追加。不升级大版本，不新增第二份配置，不搬目录，不改依赖目录、生成物和压缩产物。若原构建命令耗时极长（如完整移动端打包），分批阶段可先做语法与类型复解析，收尾再统一跑构建。

## 初始化

没有注释是这一次必须做完的。

存量命中默认先列出清单，不擅自改已有文件。用户在指令里要求清零存量技术债或清理旧代码时，按模块分批改掉命中点，每批验构建，失败就撤回该批。

空项目，或用户指定在现有项目旁新建的后端目录：接入该语言 1 个官方原生 Lint（JS/TS 用 ESLint，Python 用 Ruff，Go 用 golangci-lint），在新目录里打开高危 API 和目录边界。检查命令串行跑这个官方 Lint 和注释检查。已有代码且还没装 Lint 的老项目：不要为了高危 API 或目录边界新装 Lint。新建目录没有点名旧目录时，旧目录的注释和原有 Lint 保持不动。

### 删注释

用该语言的官方词法或语法接口找出注释的字节区间，从原文件里删掉这些区间。其它字节保持不动。禁止用正则、整行替换或整文件重排来删注释。

这些区间留下，删掉会改变编译结果：

- 首行 shebang
- Python 第 1 或第 2 行的编码声明
- Go 的 `//go:`、`//+build`、`//export`、`//line`，以及紧挨 `import "C"` 前面的 cgo 前言
- TypeScript 的 `/// <reference`

每个文件删完，立刻用同一解析器再解析。失败就还原该文件。按目录分批，每批之后编译这一批碰到的包。全部完成后跑一次原来的构建。构建失败就撤回最后一批，不手工改逻辑。

然后留一个短检查，分类方式与删除时相同。可删注释，或下面说的单独成句字符串，都失败。报错文案固定为：禁止用注释解释临时补丁或提醒下一个 Agent，请通过命名、类型或测试表达意图并直接修复根因。挂到已有的检查命令上；空项目则挂到上面的串行命令上。这个检查若放在会被 `go build ./...` 编进去的目录，第一行保持 `//go:build ignore`，用 `go run -tags ignore` 运行。只留一条需要人记得去跑的命令不够，按「写完必须检查」挂上钩子。

用仓库里真实含有 `https://` 或 `#` 颜色的文件确认这些字符还在。

- Go：`go/parser` 取注释区间，跳过上面的编译指令，从后往前删字节，再 `ParseFile`。
- Python：`tokenize` 只删除 `#` 注释，它不把三引号当注释。再用 `ast` 删除单独成句的字符串，包括模块、类、函数的文档字符串，以及函数体里丢掉的 `"""说明"""`。赋给变量、传入参数、作为返回值的字符串保留。删完用 `compile` 复核。
- JS/TS：用项目里已经安装的 TypeScript 或 Babel 取注释区间，从后往前删原文，再解析。不要使用 `removeComments: true`。JSX/TSX 中的 `{/* ... */}` 需连同外层空 `{}` 一并移除。单独成句、结果被丢掉的字符串同样删除。项目没有解析器就不删这一语言，并说明缺解析器。空项目或新建后端要先装上该语言的官方 Lint，解析器随它而来，再删注释。空项目同时打开未使用变量规则，避免把说明存进一个不用的名字。
- 其它语言：只用标准库词法器按区间删。没有词法器就跳过该语言并说明。

### 高危 API

默认只准备这三类，例外目录之外才算违规：

- `eval`、`exec`、`new Function`
- 把错误扔掉：`except: pass`、空 `catch`、显式丢掉的 `err`
- 用来拖时间的 `sleep`、`time.Sleep`

例外目录用仓库里已经负责底层封装的目录。空项目或新建后端没有这种目录时，建一个名字能看懂的目录作为唯一例外。

用官方 Lint 里对应的现成规则，报错文案写明应该改成哪种写法。已有代码先列出例外目录之外的命中。未要求清零时不改这些调用，也不把检查设为失败。要求清零时按模块分批改，改完再设为失败。不要把业务代码搬进新建目录来换通过。

### 目录边界

一对目录只在它们本来就互不引用时才加规则。规则只有一条：任何一边 import 另一边都失败。继续用现有目录名。空项目或新建后端只建两个名字本身能说明职责的目录，并用刚接入的官方 Lint 打开这条规则。

先数两边的 import。有一边已经在引用，就不要加规则，也不要搬代码。需要互相调用的两层不是这一对。已有代码且没有导入检查时，不要手写扫描器。

## 写完必须检查

编辑器红线不会替 Agent 跑这条注释检查。检查脚本是本技能目录下的 `scripts/check_comments.py`。在目标仓库根目录执行：先 `python3`，退出码 127 再用 `python`。不写 bash 脚本，也不要再包一层把输出改成追问。已有配置只追加，不覆盖别的键。检查还没在当前改动上跑通时，不要先装会拦住所有后续修改的钩子。

不带参数时，只看 `git diff` 的新增行和未跟踪源文件，给初始化当次确认用。有命中就带上那句固定报错和位置，退出码非零。

结束钩子不得因为「没被 gitignore 排除、但本来就有注释」反复追问。那些文件不是这一轮要改的。`.gitignore` 能匹配的文件不查，包括已经跟踪、后来才写进 gitignore 的文件。

钩子命令直接调用该脚本。可以加上 `--hook cursor|claude|codex|copilot|gemini|antigravity`。没加时，只要是钩子把它拉起来的（标准输入是钩子事件，或进程带有钩子环境），脚本也按同样的规则处理。因此技能更新之后，已经指向这份脚本的旧钩子会停掉反复提示，不必为这件事重跑 dune-init。只有钩子调用的是复制进项目里的旧脚本时，才需要再跑一次，把命令改回技能目录里的这份文件。

- 会话一开始把当时的命中记进 `.git`。Cursor 再挂 `sessionStart` 和 `beforeSubmitPrompt`，Claude Code 再挂 `SessionStart` 和 `UserPromptSubmit`，Antigravity 再挂 `SessionStart` 和 `PreInvocation`。这些事件只记录，输出 `{}`，退出码 0。
- 结束时只追问这份记录之后新出现的命中，同一条只追问一次。Cursor 的 `loop_count` 大于 0，Claude Code、Codex 的 `stop_hook_active` 为真，或 Antigravity 的 `continuationActive` 为真、`executionNum` 大于 0，输出 `{}`。子代理若带了 `modified_files`，只看这些路径。Antigravity 用 `rootConversationId` 把子代理和主会话算成同一次。
- 结束事件到达时还没有记录：只把当前命中记下来并放行，不用整棵工作区里的存量注释开追问。
- 认不出的事件、被中止的回合、脚本异常：输出 `{}`，退出码 0。

各家结束时的返回不能混用，用错就等于放行。下面按家列出的写法，只在该家真的用到时才套用。Cursor、Claude Code、Codex、Copilot、Gemini、Antigravity、Windsurf 里没用到的不要写。Antigravity 不是 Gemini CLI，不要套 `.gemini/settings.json` 或 `decision: deny`。

- Cursor：`.cursor/hooks.json` 的 `stop`、`subagentStop`，再加上面两个记录事件。追问时退出码 0，标准输出 `{"followup_message":"..."}`。非零退出默认放行。
- Claude Code：`.claude/settings.json` 的 `Stop`、`SubagentStop`，再加两个记录事件。追问时退出码 0，标准输出 `{"decision":"block","reason":"..."}`。不要输出 `continue: false`，那会直接结束。
- Codex：`.codex/hooks.json` 的 `Stop` 和 `SubagentStop`。输出与 Claude Code 相同。不要输出 `continue: false`。没有会话开始事件时，靠「第一次只记录」避免反复追问。项目钩子要等用户在 `/hooks` 里信任之后才会跑。
- Copilot：`.github/hooks/dune-comments.json`，`version` 为 1，事件 `agentStop` 和 `subagentStop`。追问时退出码 0，标准输出只放一个 `{"decision":"block","reason":"..."}`。这里的退出码 2 不会逼它继续。云端任务还要写 `bash` 字段，内容与 `command` 相同。
- Gemini CLI：`.gemini/settings.json` 的 `hooks.AfterAgent`。追问时退出码 0，标准输出只放 `{"decision":"deny","reason":"..."}`。不要输出 `continue: false`，那会停下且不重试。其它非零退出只当警告。
- Antigravity：`.agents/hooks.json`（App、CLI、IDE 同一份工作区文件）。`SessionStart` 和 `PreInvocation` 只记录。`Stop` 追问时退出码 0，标准输出只放 `{"decision":"continue","reason":"..."}`。这三项的命令直接写在事件数组里，不要再套一层 `hooks`。`continuationActive` 为真或 `executionNum` 大于 0 时输出 `{}`。`terminationReason` 为 `USER_CANCELED` 或 `ERROR` 时输出 `{}`。`fullyIdle` 为 false 时仍然追问，很多回合只有这一次 `Stop`。不要输出 `followup_message`，也不要 `decision` 为 `deny` 或 `block`，那些值会直接停掉。非零退出同样直接停掉。Windows 上命令只能是一条 `python "<本技能 scripts/check_comments.py 的绝对路径>" --hook antigravity`。不要写 `python3 || python`，不要用单引号。不要指到项目里只认识 Cursor 的旧脚本，那种脚本不会输出 `continue`。IDE 1.107.0（关于页 2.0.x）在 Windows 上不会启动这份文件里的命令，写对也不跑，需要更新 IDE。CLI 还会读 `%USERPROFILE%\.gemini\config\hooks.json`，工作区文件没有被执行时把同一钩子合并进去，然后完全退出再开。
- Windsurf：`.windsurf/hooks.json` 的 `pre_write_code`。只看即将写入的那份内容，不要扫仓库里其它没被 gitignore 排除的文件。新增内容里有注释时退出码 2，原因写到标准错误。退出码 0 放行，其它退出码也放行。

提交钩子用同一脚本的 `--pre-commit`，只看 `git diff --cached` 的新增行。没进暂存区的未跟踪文件不算，一个没写进 gitignore 的草稿不能挡住所有提交。已有钩子就追加，不要换掉原来的 hooks 路径。命中时用非零退出码拒绝提交，不跑完整构建。结束钩子只追问一次，所以这道提交钩子必须有。

## 把一句话写进 Lint

1. 在已经在用的 Lint 里追加一条规则。还没有 Lint 的空项目，先按初始化接入那 1 个官方 Lint，再追加。报错文案写清错在哪里、应该改成什么。
2. 放一个最小违规样本，确认输出就是这句文案，然后删掉样本。
3. 跑原来的构建。
4. 仓库里已有的同类写法先列出清单。用户要求清零存量技术债或清理旧代码时，按模块分批改掉，每批验构建。未要求时不改那些文件，也不放宽已有规则。
