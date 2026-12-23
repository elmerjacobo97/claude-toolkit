# CLAUDE.md

Personal catalog of Claude Code skills and agents. No installer; users copy folders.

## Layout

- `global/skills/<name>/SKILL.md` and `global/agents/<name>.md` → copied to `~/.claude/`.
- `project/skills/<name>/SKILL.md` and `project/agents/<name>.md` → copied to `<project>/.claude/`.

## When adding a skill or agent

1. Put it under `global/` or `project/` by scope. Copy real files, no symlinks.
2. Check it has no secrets, tokens, or absolute personal paths.
3. Add a row to the Catalog table in `README.md` (Name, Scope, Type, Description).
4. Commit with Conventional Commits (`feat: add <name> skill`).

## Git

```
Git workflow: direct
Git host: github
Base branch: main
```
