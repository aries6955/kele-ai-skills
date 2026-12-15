# Hooks 护栏初始化

触发时机（其余情况绝不加载）：
- 明确点名配置/升级 Hooks 护栏：独立旁路，只执行本份，不体检，不拉起 6 步全流程，做完就停。
- 空项目初始化：在「架构」步定型与 `dune-init` 之后自动衔接本份。
- 老项目做架构或梳理：仅当探测到项目缺少 Hooks 护栏时，用选项卡片询问用户是否一并补配，确认后再执行。

## 1. 先读真实仓库再确认

禁止编造路径与命令。生成配置前，必须先扫描真实仓库目录、构建清单（`package.json`、`pyproject.toml`、`go.mod`、`Cargo.toml`、`Makefile`）与已有钩子文件（参考 `hooks` 探测结果），整理四项事实：

- **画皮目录**：纯前端样式、展示组件、静态文案等低风险可一键撤回目录。
- **骨架目录**：后端接口、数据库 Schema 与迁移、鉴权权限、核心业务逻辑与部署配置。
- **真实命令**：仓库内实际可执行的快速检查（Lint/类型检查）与骨架模块测试命令；不存在则标「无」，严禁编造。
- **当前宿主与运行时**：确认当前实际使用的 Agent（只配这一家，不为没用到的宿主建文件）以及本机可用的 JSON 解析运行时（优先 `node`，其次 `python3`/`python`，严禁强依赖 `jq`）。

确认目录划分、真实命令与启用层级时，必须优先调用当前宿主的交互式提问工具：Cursor 的 `AskQuestion`、Claude Code 的 `AskUserQuestion`、Gemini CLI 的 `ask_user`、Antigravity 的交互提问面板。弹出可点选的选项卡片，第一项标注推荐默认。严禁只输出大段纯文本让用户打字回复。仅在无这些工具的纯命令行或无界面环境，才降级为纯文本提问。获批后再落盘。

## 2. 追加配置与两层最小脚本

脚本放入当前宿主目录（如 `.cursor/hooks/`、`.claude/hooks/`、`.agents/hooks/`）。钩子命令一律显式带解释器（如 `node <脚本>` 或 `python3 <脚本> || python <脚本>`），跨 Windows/macOS 运行，不强依赖 `chmod +x`。生成的钩子脚本本身不写注释或多余说明字符串，避免触发 `dune-init` 注释检查。已有钩子配置（尤其是 `dune-init` 的注释检查）必须合并追加，严禁覆盖或删除既有条目。Antigravity 与注释检查共用一份 `.agents/hooks.json`，按钩子名追加。

Hooks 不做事前高危命令拦截（交给宿主原生审批），也不做任何密钥、私钥、凭据或 `.env` 检查（留给安全步处理）。只配置当前实际使用的这一家 AI 宿主的以下两层钩子，**不配置或修改 `git pre-commit`，不修改 `core.hooksPath`，不执行 `git init`，严禁触碰当前项目目录以外的任何父仓库 `.git`**：

1. **改后路径分流快检（按目录轻重分流）**
   - 从 `stdin` JSON 读取改动路径：仅命中画皮目录直接放行；命中骨架目录且存在真实快检命令时，仅对受影响范围跑轻量静态/类型检查（设置超时，如 15 秒，超时放行不卡死）。

2. **完工门禁（Stop 轻追问）**
   - **本轮防作弊审计**：只查本轮新增改动里的跳过测试与绕过类型作弊项（新增 `.skip`/`xit`/`it.only`、`@ts-ignore`），不误杀正常重构删除旧测试或 CLI 正常日志；必须排除钩子脚本自身目录（`.cursor/hooks/`、`.claude/hooks/`、`.codex/hooks/`、`.github/hooks/`、`.windsurf/hooks/`、`.agents/hooks/`），防止扫描规则字面量造成自咬误报。
   - **骨架真验收**：仅当本轮改动触碰骨架目录且存在真实快速验证命令时执行；纯画皮改动直接放行。
   - **防死循环红线**：严格遵守宿主返回协议；Cursor 的 `loop_count > 0`、Claude Code 或 Codex 的 `stop_hook_active` 为真，或 Antigravity 的 `continuationActive` 为真、`executionNum` > 0 时立刻放行；识别不了事件或脚本异常时放行，绝不卡死会话。

## 3. 宿主返回协议（严禁混用）

- **Cursor**（`.cursor/hooks.json`）：`stop` 追问必须退出码 `0` 且 stdout 输出 `{"followup_message":"..."}`（非零退出默认放行）。
- **Claude Code**（`.claude/settings.json`）：`Stop` 追问退出码 `0` 且 stdout 输出 `{"decision":"block","reason":"..."}`，禁止输出 `continue: false`。
- **Antigravity**（`.agents/hooks.json`）：改后快检挂 `PostToolUse`，`matcher` 为 `write_file|edit_file`，路径取 `toolCall.args.Path`，处理函数放在 `hooks` 里，`timeout` 为 15。命中画皮或超时输出 `{}`；骨架快检失败仍退出码 `0`，用 `overwriteResult` 把失败原文交给 Agent。完工门禁挂 `Stop`，追问必须退出码 `0` 且 stdout 输出 `{"decision":"continue","reason":"..."}`。`SessionStart`、`PreInvocation`、`Stop` 的命令直接放在事件数组里，不要再包一层 `hooks`。Windows 命令只能是一条双引号的 `python "<脚本绝对路径>"`，不要 `python3 || python`，不要单引号。不要用 `followup_message`，也不要 `decision` 为 `block` 或 `deny`。非零退出会被忽略并放行。这不是 Gemini CLI。IDE 1.107.0（关于页 2.0.x）在 Windows 上不会启动这些命令。CLI 再把同一钩子合并进 `%USERPROFILE%\.gemini\config\hooks.json`。
- **其它宿主**（Codex / Copilot / Gemini CLI / Windsurf）：严格对齐 `../dune-init/SKILL.md` 中的事件名与返回协议。

## 4. 强制红蓝演练与完成

落盘后必须在当前会话跑通 2 次最小实测，并在回复里给出命令、退出码与关键输出原文（未验证不算完成）：

1. **干净基线实测**：在不放临时样本时直接运行 `Stop` 钩子，确认直接放行（验证不会自咬钩子脚本本身）；若项目启用了 `dune-init` 注释检查，同步确认新生成的钩子脚本通过该检查（退出码 `0`）。
2. **完工门禁实测**：用临时样本模拟新增 `.skip` 或 `@ts-ignore`（或骨架报错），确认 `Stop` 返回该宿主正确的追问 JSON，且带熔断标志（`loop_count > 0`、`stop_hook_active: true` 或 `continuationActive: true`）时正常放行。Antigravity 另测一次 `PostToolUse`：画皮路径输出 `{}`，骨架快检失败输出 `overwriteResult`。

演练结束后清除全部临时样本，确认工作区无残留，并提示用户将钩子配置与脚本提交至 Git 团队共享。若实测失败且无法当场修通，撤回本次新增的钩子配置与脚本并停下说明。
