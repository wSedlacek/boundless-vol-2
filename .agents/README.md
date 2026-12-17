# Agent skills

Canonical project skills live in [`skills/`](./skills/). Each skill is a directory with a `SKILL.md` (Agent Skills format).

## Harness layout

One tree, several discovery roots. Only Claude, Codex (legacy), and Grok Terminal need the extra dirs; everything else reads `.agents/skills` natively.

| Path | Role |
| --- | --- |
| `.agents/skills/` | **Source of truth.** Native for Codex, Cursor / Grok Build (Agents Window), Antigravity, Gemini CLI, OpenCode, T3, Zed, and most other harnesses. |
| `.claude/skills` → `../.agents/skills` | Claude Code discovers only `.claude/skills`. |
| `.codex/skills` → `../.agents/skills` | Codex legacy path + Grok Build compatibility. |
| `.grok/skills` → `../.agents/skills` | Grok Build Terminal UI (Agents Window already uses `.agents/skills`). |

Do **not** also install the same skills under `.cursor/skills/` or copy trees under `.github/skills/`. Cursor / Grok Build and Copilot already read `.agents/skills`; a second copy makes the skill list twice.

Antigravity loads workspace skills from `.agents/skills/` (one level deep) and also reads root `AGENTS.md` / `GEMINI.md`.

## Adding a skill

1. Create `.agents/skills/<name>/SKILL.md` with `name` + `description` frontmatter (`name` must match the directory).
2. Put optional `references/`, `scripts/`, `assets/`, or `agents/openai.yaml` beside it.
3. Run `python3 .agents/check-skills.py` and confirm every harness symlink still resolves.

## Check

```sh
python3 .agents/check-skills.py
```
