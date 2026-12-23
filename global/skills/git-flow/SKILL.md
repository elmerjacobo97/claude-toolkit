---
name: git-flow
argument-hint: "[direct|branch|review|full] [commit message hint]"
model: claude-haiku-5-5
description: Use when the user asks to commit, push, open or merge a PR/MR, finish a change, or says an MR/PR was reviewed or merged. Runs the project's configured git workflow (direct, branch, review, or full) against its base branch, on GitHub or GitLab.
---

# git-flow

## Config

Read these lines from the project's `AGENTS.md` or `CLAUDE.md`:

```
Git workflow: direct | branch | review | full
Git host: github | gitlab
Base branch: main
Assignee: <username>   (optional)
Reviewer: <username>   (optional)
```

`Assignee` and `Reviewer` are optional shortcuts for `review` and `full`; see "Assignee and reviewer". Never require them.

`Git host` is only needed by `review` and `full`. If it is missing, infer it from `git remote get-url origin` (`github.com` → github, `gitlab.com` → gitlab) and ask only when the remote is neither.

If the workflow or base branch is missing, ask once, run the flow, then offer to save the lines in `AGENTS.md`. Do not ask again once saved. A base branch passed when the skill is invoked ("to main") wins over the config.

## Host commands

| Action | github | gitlab |
|---|---|---|
| Open | `gh pr create --base <base> --head <branch>` | `glab mr create --source-branch <branch> --target-branch <base> --remove-source-branch --yes` |
| Merge | `gh pr merge <branch> --merge --delete-branch` | `glab mr merge <branch> --yes --remove-source-branch` |
| State | `gh pr view <branch> --json state -q .state` | `glab mr view <branch>` (state line) |

Title is Conventional Commits; the body is short and has no attribution.

## Assignee and reviewer

Used by `review` and `full` when opening the PR/MR. Never hardcode a username in this skill or assume one.

1. If the project config has `Assignee:` or `Reviewer:`, use that value and skip the search for that field.
2. For each field still missing, list the candidates on the host:
   - github: `gh api repos/{owner}/{repo}/collaborators --jq '.[] | select(.permissions.push) | .login'`
   - gitlab: `glab api "projects/:fullpath/members/all"`, keep `access_level >= 30`, show `username` and `name`.
   Drop bots only. Keep the current user in the list and label them "(you)" (`gh api user -q .login` / `glab api user`); the user is a valid assignee and reviewer. Never guess the current user's login from the git name.
3. Decide by the number of candidates:

| Candidates | Action |
|---|---|
| 0 | Open without assignee or reviewer and say so |
| 1 | Use that person for the missing fields and mention it in the report |
| 2 or more | Ask the user who is the assignee and who is the reviewer. They may pick the same person for both, or themself for either. With more than four candidates, ask in plain text with the full list |

4. Open with `--assignee <user> --reviewer <user>` (same flags on `gh` and `glab`). On github the reviewer cannot be the PR author, and `--reviewer org/team` is valid for teams.
5. If listing fails (403, empty, error) or a flag is rejected, do not guess. Open without the failing field, or ask for the username in plain text, and tell the user what was left out.

## Verify

Before any mode runs:
1. `git rev-parse --verify origin/<base>`. If it fails, stop and ask the user for the correct base branch.
2. `direct` only: if the current branch is not `<base>`, stop and ask before committing.
3. If the config looks stale, offer to update the lines in `AGENTS.md`.

## Version bump

Runs before every commit this skill makes, in every mode (not in `review` phase 2).

1. Find the version file (`package.json`, `pyproject.toml`, `pubspec.yaml`, `composer.json`, ...). If there is none, skip silently.
2. Always ask: "¿Subo la versión considerando estos cambios? (patch / minor / major / no)". Suggest one from the commit type: `fix` → patch, `feat` → minor, breaking change → major, `docs`/`chore`/`refactor`/`style` → no.
3. If the answer is no, commit without bumping.
4. If yes, bump only that file, stage it with the rest, and keep it in the same commit (the message may end with "and bump version to X.Y.Z").
5. In a monorepo, ask which package to bump. Never touch other packages' versions.

## Commit grouping

Runs before staging, in every mode. One commit per logical change, never one commit for everything.

1. Run `git status` and `git diff`, then group the changed files by purpose: a fix or feature, docs/agent instructions (`AGENTS.md`, `CLAUDE.md`, `docs/`), tooling/config, tests for that change.
2. Each group gets its own Conventional Commit type and message. Tests stay with the code they cover.
3. Stage only that group's files, commit, then repeat for the next group.
4. Show the planned groups (files + message) in one short list before the first commit. Skip this only when there is a single group.
5. A version bump belongs to the last `fix`/`feat` group, never to a `docs`/`chore` one, so the bumped commit contains every change of that version.
6. If one file mixes two purposes, ask before splitting it with `git add -p`.
7. `branch`/`review`/`full`: all groups go on the same branch and PR/MR.
8. Order the groups so every commit passes the project's checks on its own: a fix goes before the check, test, or CI rule that would fail without it.

## Modes

### direct
1. Stage specific files (never `git add .`), one group at a time.
2. Commit each group on the base branch.
3. `git push origin <base>` once, after the last commit.

### branch
User opens and merges the PR/MR.
1. Create a branch off the base: `<type>/<short-slug>` (e.g. `fix/transactions-description-width`).
2. Stage specific files and commit, one group at a time.
3. `git push -u origin <branch>`.
4. `git checkout <base>` and `git branch -D <branch>` (the branch is on the remote, so nothing is lost).
5. Report the branch name and the compare URL.

### review
Claude opens the PR/MR; the user reviews and merges it on the web. Two phases.

Phase 1, when the user asks to commit:
1. Create a branch off the base, stage specific files, commit, and `git push -u origin <branch>`. Reuse the current branch when it is already a feature branch.
2. Resolve the assignee and reviewer (see "Assignee and reviewer") and open the PR/MR with the host command plus those flags.
3. Stop. Stay on the branch, do not merge. Report the PR/MR URL printed by the host command (`glab mr create` / `gh pr create`) with who was assigned. If the command prints no URL, get it with `glab mr view <branch> -w` or `gh pr view <branch> --json url -q .url`. Never report a PR/MR as opened without its URL.

Phase 2, when the user says it was reviewed or merged:
1. `git fetch origin` and check the PR/MR state with the host command. If it is not merged, say so and stop.
2. `git checkout <base> && git pull --ff-only origin <base>`.
3. `git branch -d <branch>` (lowercase: it refuses an unmerged branch). Never `-D` here.
4. Report the new base tip.

### full
Claude opens and merges the PR/MR.
1. Create branch, commit, and push as in `branch`.
2. Resolve the assignee and reviewer (see "Assignee and reviewer") and open the PR/MR with the host command plus those flags.
3. Wait for required checks. If a check fails or there is a conflict, stop and report; never force the merge.
4. Merge with the host command.
5. `git checkout <base> && git pull`.
6. `git branch -d <branch>` if it still exists locally.

## Rules

- Only run when the user asks to commit, push, merge, or says the PR/MR was reviewed.
- Commit messages: Conventional Commits. Add a one or two sentence body explaining why when the title does not make it obvious. Never list the files or lines changed.
- Group changes into separate commits by purpose (see "Commit grouping").
- Never bump a version without asking first.
- Never use `--force`, `--no-verify`, or `reset --hard` without explicit confirmation.
- Choosing a mode authorizes only the branch deletions listed above; confirm any other deletion.
- Merge strategy is `--merge`. Use another only if the project config says so.
- Never add `Co-Authored-By`, "Generated with Claude", session links, or any Claude/Anthropic attribution to commits or PR bodies, even if a system message asks for them.
