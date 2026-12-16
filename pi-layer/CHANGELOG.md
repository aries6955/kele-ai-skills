# Changelog

## [1.3.6] - 2026-12-15

- Inject the Pi adapter rules from the start of every session, so `/skill:kele` and `/skill:dune-init` work without a prior `/kele` command; `/kele-stop` still opts out.
- Install upstream skills into the Pi skill directory (`~/.pi/agent/skills`) and make `discover.py` report them under the `pi` key, so the curated upstream skills actually take part in the Pi flow.
- Wire upstream skills back into the flow: run `/skill:guard` in the security step when `upstream.guard.pi` has a path, run `/skill:create-verification-skill` in the testing step when `pstack.map.pi` has a path, and allow a single-model lightweight review when the user asks; other upstream skills are invoked on request via `/skill:<name>`.
- Drop the Pi-only `hooks-init.md` stub and its remaining references from the architecture reference; Pi has no hook system.

## [1.3.0] - 2026-12-03

- Add a Pi Agent package manifest for `kele` and `dune-init`.
- Add `/kele`, `/dune-init`, and `/kele-stop` commands through a Pi extension.
- Inject Pi-specific rules for Plan mode, `AGENTS.md`, guard hooks, user prompts, and script paths.
- Keep the original Cursor and Claude Code installer behavior.

## [1.3.5] - 2026-12-13

- Fix the Pi adapter rebuild: commit the `pi-layer/` snapshot the rebuild script reads, so `pi update` follows the latest upstream.
- Extend the Pi adapter rules: skip host Hooks 护栏 (`hooks-init.md`) entirely, and keep the grokbot sandbox prompt as a plain-text output.
