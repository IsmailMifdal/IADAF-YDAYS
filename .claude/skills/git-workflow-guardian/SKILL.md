---
name: git-workflow-guardian
description: Checks the Git state against the IADAF branch policy and proposes safe corrections. Use before starting a task or feature, creating or renaming a branch, committing, pushing, opening or reviewing a pull request, preparing a release, or whenever the developer is on main/dev_v1/develop, in detached HEAD, mid-merge/rebase, or unsure which branch to use. Also use to answer questions about branch naming, PR targets, the release path, or the migration from dev_v1/develop to dev/main.
allowed-tools: Bash(python3 .claude/skills/git-workflow-guardian/scripts/guardian.py *), Bash(git status *), Bash(git branch *), Bash(git log *), Bash(git rev-parse *)
---

# Git workflow guardian

Detects workflow mistakes early, explains them, and proposes the safe fix. It never
changes Git state by itself.

The rules live in [`policy.json`](policy.json) (single source of truth, aligned with
`CONTRIBUTING.md`); the checks live in [`scripts/guardian.py`](scripts/guardian.py).
Do not restate or reinvent the rules: run the script and report what it says.
Human documentation: [README.md](README.md). Migration plan: [MIGRATION.md](MIGRATION.md).

## 1. Diagnose first (read-only, run without asking)

From the repository root:

```bash
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py            # full check
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py branch-name <name>
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py pr --base <base> [--head <head>] [--title "<title>"] [--body "<body>"]
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py migration
```

On Windows, use `python` or `py -3` if `python3` is missing. Add `--json` to parse the
output, `--policy target` to preview the proposed convention. Exit codes: 0 fine,
1 warning, 2 blocking, 3 the check itself could not run.

The script reads local refs only. If it reports stale or missing remote branches,
offer `git fetch origin` and say it contacts the remote; do not run it silently.
`pr --github <number>` reads the PR through `gh` (network): say so before using it.

## 2. Report

For every WARNING or BLOCKING finding, tell the developer, in this order:

1. the problem, in one sentence;
2. the rule it breaks (the script gives it);
3. the relevant Git state (branch, upstream, working tree, ancestry);
4. the safe correction;
5. the exact command, marked as **not run**;
6. a question asking for approval when the command changes anything.

Levels: **INFO** (no action needed), **WARNING** (probable mistake: fix before the PR),
**BLOCKING** (stop: production, a protected branch, a secret, or a destructive step).
On BLOCKING, do not continue the requested task until the developer has chosen a fix.

Ancestry is `verified` (computed from history), `likely` (inferred: say so) or
`unknown` (say why: shallow clone, missing refs, unrelated history). Never present a
`likely` or `unknown` result as a fact, and never infer a base from a branch name.

## 3. Scenarios

| Situation | What to do |
|---|---|
| **New feature** | Run the check. From an up-to-date integration branch (`dev_v1` today), propose `git switch -c <name>` with a compliant name from `branch-name`. Current policy needs the Linear task number: ask for it rather than inventing one. |
| **Small fix** | Same path, lighter: a short-lived `fix/…` branch and a PR to the integration branch. Reviews and CI still apply: never suggest skipping them. |
| **On `main` (or another protected branch)** | Refuse to edit application files there. Propose `git switch -c <work-branch>`, which carries uncommitted changes along. Commits already made on the protected branch: explain the options and let the developer decide, because removing them is destructive. |
| **Wrong branch name** | Explain the convention, give the suggested name. Local, unpublished branch: offer `git branch -m`. Published branch: explain that the remote branch and any open PR keep the old name; renaming means a new push, retargeting the PR and deleting the old branch, each with approval. Never rename automatically. |
| **Release** | Run `pr --base <production> --head <branch>` and explain the release path of the active policy (today `dev_v1 → develop → main`; target `dev → main`). Approval of the project lead and green checks are required. Never merge, tag or deploy. |
| **Uncommitted work on the wrong branch** | Preserve it. Safe default: `git switch -c <branch>` (keeps changes). If the target branch exists and switching would conflict, explain commit-then-cherry-pick or stash, and wait for a choice. |
| **Migration** | Run `migration`. Report the gap (no `dev` yet, `dev_v1` and `develop` still in use). Point to MIGRATION.md. Create, rename or delete no shared branch. |

## 4. Approval rules

Run on your own only read-only commands: the script, `git status`, `git log`,
`git branch --list`, `git rev-parse`, `git diff`.

Everything that changes state is proposed, then run only after the developer approves
that specific command: creating or switching branches, renaming, committing, pushing,
fetching.

Never run, even when asked indirectly: `git reset --hard`, `git clean -f`,
`git push --force` to a protected branch, branch deletion on the remote, remote
renames, merges into `main`, rebases of published history, `git stash`, checkouts
that discard changes, `gh pr merge`, production deployments. If the developer really
needs one, explain the consequence and let them run it in their own terminal.

Commit and push only with the developer's explicit authorization, staging explicit
paths (`git add <path>`), never `git add .` or `-A`.

## 5. Automatic guard

`.claude/settings.json` registers `scripts/guardian.py hook` for every Bash command (it
returns at once unless the line contains `git`, `gh` or `eval`, including inside
`bash -c`, `$( … )` or after `cd`), and `session-start` at the beginning of a session. The
hook denies the dangerous cases (push or commit to a protected branch, `git add .`,
staged secrets, `gh pr merge`, production deploys) and asks for confirmation on
destructive ones. When a command is denied, read the reason, explain it, and propose
the recovery it gives; do not try another spelling of the same command.

If Claude Code shows "git-workflow-guardian did not run" or "is NOT checking", the guard
is off for that command: say so to the developer instead of carrying on silently.

This guard is a convenience, not an enforcement: only GitHub branch rules protect the
shared branches (see README).
