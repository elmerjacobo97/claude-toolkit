# claude-toolkit

My personal Claude Code skills and agents, organized by scope. No installer: copy the folder you want.

## Layout

| Folder | Copy to | Scope |
| --- | --- | --- |
| `global/skills/<name>` | `~/.claude/skills/` | Available in every project |
| `global/agents/<name>.md` | `~/.claude/agents/` | Available in every project |
| `project/skills/<name>` | `<project>/.claude/skills/` | One project only |
| `project/agents/<name>.md` | `<project>/.claude/agents/` | One project only |

## Usage

```bash
# global skill
cp -R global/skills/git-flow ~/.claude/skills/

# project skill
cp -R project/skills/<name> /path/to/project/.claude/skills/
```

## Catalog

| Name | Scope | Type | Description |
| --- | --- | --- | --- |
| `git-flow` | global | skill | Runs the project's configured git workflow (direct, branch, review, full) on GitHub or GitLab |
| `forge-bookmarks` | global | skill | Manage Forge bookmarks with forge-cli |
| `forge-flows` | global | skill | Map a project's modules and flows into Forge |
| `forge-ideas` | global | skill | Capture and manage Forge ideas |
| `forge-notes` | global | skill | Save and search Forge notes (personal knowledge base) |
| `forge-projects` | global | skill | Manage Forge Dev Board projects |
| `forge-resources` | global | skill | Manage Forge link resources |
| `forge-tickets` | global | skill | Manage Forge Dev Board tickets |
| `forge-weekly` | global | skill | Build the weekly Forge activity report |
| `kanboard` | global | skill | Read and update Kanboard cards, and propose moving them after an MR |

## License

MIT
