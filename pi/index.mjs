import { dirname } from "node:path";
import { fileURLToPath } from "node:url";

const packageRoot = dirname(dirname(fileURLToPath(import.meta.url)));
const keleDir = `${packageRoot}/skills/kele`.replaceAll("\\", "/");
const duneDir = `${packageRoot}/skills/dune-init`.replaceAll("\\", "/");

const PI_ADAPTER = `
你正在 Pi Agent 中运行. 以下规则优先于 kele/dune-init skill 里针对 Cursor, Claude Code 或其它宿主的描述.

- Pi 没有 Plan 模式. 用户说「先给方案」「别改文件」「只做规划」时, 只读仓库并输出计划, 获批前不改文件.
- Pi 的技能命令是 /skill:kele 和 /skill:dune-init. /kele 与 /dune-init 只是本 extension 的别名.
- Pi 只使用 AGENTS.md. 不要为 Pi 创建或修改 CLAUDE.md.
- 不要运行 Cursor/Claude 的 guard 技能或 hooks, 即使 discover.py 报告了 cursor/claude 路径. 安全步骤只执行 references/security.md 的本地硬约束.
- Pi 没有 AskUserQuestion, AskQuestion 或选项卡卡片. 用简洁纯文本提问, 第一项给推荐默认值, 不要声称已弹出卡片.
- 上游技能只是参考文件, 不是 Pi 命令. 需要时按路径读取, 不要调用 /guard, /interrogate 等宿主命令.
- KELE_DIR = ${keleDir}
- DUNE_DIR = ${duneDir}
- 运行脚本用 python. 例如: python "${keleDir}/scripts/discover.py"
- Pi 下上游为空时直接使用 kele 自带的 references, 不要求安装 Cursor/Claude 上游技能.
- dune-init 在 Pi 中没有结束钩子. 只使用 git pre-commit 兜底, 不要写 Cursor, Claude Code, Codex, Copilot, Gemini 或 Windsurf 的 hook 配置.
`.trim();

let active = false;

export default function piPackage(pi) {
  const runSkill = (command, args, ctx) => {
    active = true;
    const request = [command, args.trim()].filter(Boolean).join(" ");
    if (ctx.isIdle()) {
      pi.sendUserMessage(request, { expandPromptTemplates: true });
    } else {
      pi.sendUserMessage(request, {
        deliverAs: "followUp",
        expandPromptTemplates: true,
      });
    }
  };

  pi.registerCommand("kele", {
    description: "运行 kele 项目体检与改造流程",
    handler: async (args, ctx) => runSkill("/skill:kele", args, ctx),
  });

  pi.registerCommand("dune-init", {
    description: "运行 Pi 适配的 dune-init",
    handler: async (args, ctx) => runSkill("/skill:dune-init", args, ctx),
  });

  pi.registerCommand("kele-stop", {
    description: "停止注入 kele/dune-init 的 Pi 适配上下文",
    handler: async (_args, ctx) => {
      active = false;
      ctx.ui.notify("已停止 kele Pi 适配上下文", "info");
    },
  });

  pi.on("before_agent_start", (event) => {
    if (!active) return undefined;
    return { systemPrompt: `${event.systemPrompt}\n\n${PI_ADAPTER}` };
  });
}
