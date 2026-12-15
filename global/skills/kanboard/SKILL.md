---
name: kanboard
description: Read and update the team's Kanboard board (cards, sprint, columns, comments). Use when the user asks about the board, their cards or sprint tickets (what is pending, what a ticket such as S2-10 is about, how the sprint is going, move/close/comment/create a card), and after opening or merging an MR in a registered project. Not for Forge boards (use forge-tickets).
---

# Kanboard

Answer in the user's language, in plain words.

Everything goes through `python3 ~/.claude/skills/kanboard/scripts/kanboard.py`. Do not call the API any other way.

## Personal files

- `~/.config/kanboard.env`: `KANBOARD_USER` and `KANBOARD_TOKEN`. Never read, print or copy it; only the script uses it. If it is missing, ask the user to create it in their own terminal (not in the chat) and `chmod 600` it.
- `~/.config/kanboard/projects.json`: which repositories use a board, and how. None of this goes into the repository or its `AGENTS.md`: the rest of the team may not follow this workflow.

If `projects.json` does not exist yet, create it with this shape:

```json
{
  "url": "https://kanboard.example.com/jsonrpc.php",
  "projects": {
    "<origin remote URL>": {
      "id": 1,
      "name": "Board name",
      "flow": [{ "when": "the MR is merged and deployed", "column": "Validating" }]
    }
  }
}
```

## First: is this project registered?

`kanboard.py config` shows the configuration of the current repository.

- **Registered:** follow its `flow`.
- **Not registered and the user did not ask about the board** (for example, they just opened an MR): say nothing.
- **Not registered and they did ask:** list the boards with `kanboard.py projects`, ask which one it is and how they use its columns (`kanboard.py columns --project ID`), and add it to `projects.json` in the same shape as the existing entries. The key is the URL of the `origin` remote. If the project has no board, register nothing.

## Reading (no permission needed)

| Command | For |
|---|---|
| `mine` | My open cards |
| `list [--lane "Sprint 2"] [--closed]` | Cards of the project |
| `show S2-10` | Description and comments of a card (reference or number) |
| `columns`, `projects` | Columns and boards |

## Writing (always confirm first)

Before any write, show which card, which change and the exact comment text, and wait for a "yes". The approval covers only that. Comments and moves appear under the user's name and the whole team sees them.

| Command | For |
|---|---|
| `move S2-10 Doing` | Move to a column |
| `comment S2-10 "text"` | Comment |
| `assign S2-10` | Assign the card to the user |
| `time S2-10 3 [--title "..."]` | Log hours spent (adds a done subtask) |
| `close S2-10` | Close |
| `create "title" --column To-do --lane "Sprint 2" [--ref S2-16] [--description "..."] [--tag backend] [--mine]` | Create a card |

Write card titles and comments in the language the board uses.

Afterwards, read the card with `show` and report what actually happened: the board may run automatic actions (for example, `close` may also move the card to **Done** and add a comment).

## Time spent

When proposing to move a card to the testing column, also propose the hours to log. The number is **what a full-stack developer with 4 years of experience would have needed doing the work by hand**, not how long the AI or this session took. Count understanding and reproducing the problem, reading docs, coding, manual testing, checks, commit and MR, and verifying the deployment.

Show the breakdown, say it is an estimate of manual work, and wait for the user to confirm or change the number. Check `show` first: if the card already has hours, say so instead of adding on top.

## Reminding about the card while working

Only in registered projects. The task is identified by the id in the branch name and commits (`S2-12`). If there is no id, do not guess: ask.

Follow the project's `flow`. Each step says when it happens (`when`) and which column the card goes to (`column`). When it happens, propose the change in one line; do not apply it without the "yes".

For a step that depends on a deployment: after the merge, check that the branch pipeline succeeded (`glab ci list --ref <branch>` or `gh run list --branch <branch>`). If it is still running, say so and do not propose the move yet. If it failed, say so and leave the card where it is.
