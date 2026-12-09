# Git workflow guardian

A Claude Code skill, a read-only checker and two narrow hooks that catch Git workflow
mistakes before they reach a shared branch: work on `main`, a branch started from the
wrong base, `git add .`, a staged `.env`, a PR to the wrong target, a release that
skips staging.

With 5 to 8 people pushing to the same repository, these mistakes cost a revert, a
blocked CI or a leaked secret. The guardian explains the rule, shows the Git state and
proposes the fix; it never changes anything on its own.

| File | Role |
|---|---|
| [`policy.json`](policy.json) | **The only place the rules live**: branches, prefixes, ticket format, PR paths, sensitive files. Two policies: `current` (default) and `target` (proposal) |
| [`scripts/guardian.py`](scripts/guardian.py) | Deterministic checks, Python 3.8+ standard library, no network |
| [`SKILL.md`](SKILL.md) | What Claude does with the results: scenarios, approval rules |
| [`tests/test_guardian.py`](tests/test_guardian.py) | 53 tests on throw-away repositories |
| [`MIGRATION.md`](MIGRATION.md) | Plan to move from `dev_v1`/`develop` to `dev`, awaiting approval |
| [`../../settings.json`](../../settings.json) | Registers the hooks for everyone who clones the repository |

`CONTRIBUTING.md` remains the reference for humans; `policy.json` mirrors it. Change
both in the same PR.

## Use it

**In Claude Code**, ask in plain words ("start a feature for the dashboard", "is my
branch OK?", "prepare the release PR") or type `/git-workflow-guardian`. Claude runs
the check, reports, and asks before running any command that changes state.

**In a terminal**, from the repository root (`python` or `py -3` on Windows):

```bash
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py                 # full check
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py branch-name feat/ism-42-user-dashboard
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py pr --base dev_v1 --title "feat(ui): add the dashboard (ISM-42)"
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py pr --github 123  # also reads the PR with gh (network)
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py migration        # gap with the target convention
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py --policy target  # preview the proposal
```

Options: `--json` for scripts, `--repo PATH`, `--config PATH`. Exit codes: `0` nothing
above INFO, `1` warning, `2` blocking, `3` the check could not run (not a repository,
bad policy, git missing).

## What is checked

| Area | Checks | Level |
|---|---|---|
| Branch | Detached HEAD | WARNING |
| | Merge, rebase, cherry-pick, revert or bisect in progress | WARNING |
| | On a protected branch with changes or unpushed commits | BLOCKING |
| | On a protected branch, clean | WARNING on `main`, INFO otherwise |
| | Name against the active policy, with a suggested name; missing task number | WARNING |
| | Branch of the previous convention (target policy) | WARNING |
| Base | Expected base branch missing locally | WARNING |
| | Local base behind its remote-tracking branch | WARNING |
| | Fork point: **verified** (merge-base with the expected base), **likely** (another permanent branch is a closer fork point), **unknown** (shallow clone, unrelated history, refs not fetched) | WARNING when likely wrong or unknown |
| | Commits behind the base | INFO; WARNING beyond 20 |
| Working tree | Staged, modified, untracked counts | INFO |
| | Sensitive file staged (`.env`, keys, credentials…) | BLOCKING |
| | Sensitive file untracked and not ignored | WARNING |
| Remote | No `origin`, never fetched, last fetch older than 7 days, shallow clone | INFO |
| Pull request | Source → target is an approved path | BLOCKING towards `main`/staging, WARNING otherwise |
| | Title `<type>(<scope>): <subject> (ISM-<n>)`, body `Fixes ISM-<n>` | WARNING |
| | Head behind base (local refs) | INFO/WARNING |
| | With `--github`: review decision, failing checks, behind base | WARNING |
| | Release PR: who approves, which merge method | INFO |

Ancestry is always computed from history (`git merge-base`), never from branch names.
Branch protections are **not** read: only an administrator can see them, so the
guardian never claims they are on.

## Automatic versus manual

| Runs automatically | Proposed, runs only after approval | Never run by the guardian or by Claude |
|---|---|---|
| The checks above (read-only) | `git switch -c`, `git switch` | `git reset --hard`, `git clean -f` |
| At session start: a one-line summary for Claude, only when something is wrong | `git branch -m` of a local branch | `git push --force` to a protected branch |
| Before each `git …` or `gh …` command run by Claude: the hook | `git fetch` (network) | Deleting or renaming a remote branch |
| | `git commit`, `git push` of a work branch | Merging into `main`, `gh pr merge` |
| | `git merge <base>` to update a branch | Rebasing published history |
| | | `git stash`, checkouts that discard changes |
| | | Production deployment |

### The hooks

`.claude/settings.json` registers two hooks, active for anyone who opens the project
in Claude Code (next to the `feature-retrospective` hooks, which do not interact with them):

- **SessionStart** (`startup`, `resume`): runs the check and, only if there is a
  WARNING or BLOCKING finding, gives Claude a one-line summary. No network.
- **PreToolUse** on every Bash command, without an `"if"` filter: a test in a live session
  showed that `"if": "Bash(gh *)"` lets `bash -c 'gh pr merge 1'` and `echo "$(gh pr merge 1)"`
  through. The script returns at once when the command does not contain `git`, `gh` or
  `eval` (about 0.1 s per Bash command, mostly Python start-up). It never rewrites the command,
  and answers:

| Decision | Cases |
|---|---|
| **deny** | Push, commit, cherry-pick, merge or rebase on a protected branch; push `--all`/`--mirror`; deleting or renaming a protected branch; `git add .`/`-A`; commit with a staged secret; `gh pr merge`; `gh pr create` on a forbidden path; production `gh workflow run`; `gh repo delete` |
| **ask** (the developer confirms) | Force push to a work branch; remote branch deletion; release tags; `reset --hard`; `clean -f`; discarding checkouts and restores; `stash`; local branch deletion; renaming a published branch; rebasing a published branch; history rewriting (`filter-branch`, `gc --prune`) |
| **warn** (runs, with a message) | Commit or push from a badly named branch; PR title or body not compliant |
| nothing | Everything else (`status`, `log`, `diff`, `fetch`, `push` of a work branch, dry runs) |

Escape hatches, set **by the developer** in the shell that starts Claude Code:

- `GIT_GUARDIAN_ALLOW_PROTECTED=1`: turns "deny" into "ask" for commits, merges and
  non-forced pushes on `dev_v1`/`develop` (an authorized exception, such as the project
  lead resolving a release). Never for `main`.
- `GIT_GUARDIAN_DISABLE=1`: switches the hook off.
- `GIT_GUARDIAN_POLICY=target`: evaluates against the proposed convention.

**What the parser understands.** This is a subset of shell syntax, not a full parser:
lists and pipes (`&&`, `||`, `;`, `|`, new lines), subshells `( … )`, `cd`/`pushd` (later
git commands are checked in that directory), environment prefixes (`FOO=1 git …`),
wrappers (`env`, `sudo`, `command`, `time`, `nohup`, `exec`, `nice`, `timeout`, `xargs`,
`stdbuf`, with their options), `bash`/`sh`/`zsh -c '…'` (also `-lc`, `-ec`), `eval '…'`,
`$( … )` and backticks (also inside double quotes and unquoted here-documents),
redirections, and `git -C`. Here-document bodies are data, not commands. Not understood:
variables used as commands (`$GIT push`), aliases and shell functions, scripts run from
files (`./release.sh`), `cd` to a path built from variables. A line with unbalanced quotes
is checked from a rough split and gets warning GWG080.

**When something breaks, the command runs, and Claude Code says so.**

| Failure | Behaviour |
|---|---|
| `python3` missing, or the script killed | The settings command prints "git-workflow-guardian did not run … NOT checked" (shown to the developer) |
| Script error, `policy.json` missing or invalid | The hook prints "git-workflow-guardian is NOT checking this command: <error>" to the developer and to Claude, and allows the command |
| The command runs outside a Git repository (wrong path) | Nothing to check: git itself fails there |
| The hook exceeds its 15 s timeout | Claude Code reports a hook error and runs the command |

**`ask` depends on the permission mode.** In a live test (Claude Code auto mode), the hook answered `ask` for `git reset --hard …` and the command ran without a confirmation prompt being visible to the assistant. Only `deny` stops a command in every mode; the cases in the **ask** row are protected by the developer's attention, not by the hook alone.

Failing closed would block every developer on a broken Python install; failing silently
would let people believe they are protected. On Windows, Claude Code runs hooks through
Git Bash: if `python3` is not on its `PATH`, you will see the "did not run" message.
Install Python 3 or create the alias.

## Current and target policies

| | `current` (active) | `target` (proposal) |
|---|---|---|
| Integration | `dev_v1` | `dev` |
| Staging | `develop` (→ `staging` server) | none |
| Production | `main` | `main` |
| Work branches | `<feat\|fix\|docs\|perf\|test\|refactor\|build\|ci\|chore>/ism-<n>-<slug>` | `<feature\|fix\|docs\|chore\|refactor\|test\|perf\|build\|ci>/[ism-<n>-]<slug>` |
| Task number | Required in branch and PR title | Optional in branch, **still required in the PR title**, configurable (`ticket_in_name`, `ticket_in_title`) |
| Hotfix | `hotfix/ism-<n>-<slug>` from `main`, then back-merge to `develop` and `dev_v1` | `hotfix/<slug>` from `main`, then back-merge to `dev` |
| Release | `dev_v1 → develop → main` | `dev → main` |

```mermaid
flowchart LR
  subgraph target ["Proposed workflow (target policy)"]
    direction LR
    F["feature/user-dashboard"] -- "PR, 2 approvals, CI green, squash" --> D["dev"]
    S["fix/login-error"] -- "PR, 2 approvals, CI green, squash" --> D
    D -- "release PR, project lead, merge commit" --> M["main (production)"]
    H["hotfix/…"] -- "PR from main" --> M
    M -. "back-merge after a hotfix" .-> D
    D -. "git switch -c" .-> F
    D -. "git switch -c" .-> S
  end
```

The target policy drops the staging branch. Today `develop` deploys the staging server
(`ci.yml`, `deploy.yml`, GitHub environment `staging`): MIGRATION.md lists what must
replace it before the switch.

To activate the target policy after the team approves it, change `active_policy` in
`policy.json` in the same PR as the migration (see MIGRATION.md). Until then, use
`--policy target` or `GIT_GUARDIAN_POLICY=target` to preview it.

## Test

```bash
python3 -m unittest discover -s .claude/skills/git-workflow-guardian/tests -v
```

64 tests, about 30 seconds, no network. They create repositories in a temporary
directory with an isolated Git configuration, and never touch the project's branches.
Covered: valid and invalid names in both policies; suggestions; work on `main`;
detached HEAD; dirty tree and staged secrets; missing base branch; outdated local base;
missing remote; wrong base (`main` instead of `dev_v1`); hotfix base; unrelated
history; merge in progress; published branch rename; PR paths and titles; releases in
both policies; GitHub metadata; every hook decision; compound, wrapped and nested
commands; here-documents; `cd` tracking; unbalanced quotes; missing or invalid
`policy.json`; and the exact hook commands of `.claude/settings.json` run through `sh`,
including with `python3` missing.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `GWG050 … is not available locally` | The base branch was never fetched: `git fetch origin dev_v1` (network). With `--policy target`, `dev` does not exist yet: expected until the migration. |
| `GWG054 Cannot establish where this branch starts` | Shallow clone (`git fetch --deepen=200`), refs not fetched, or a branch created with `--orphan`. |
| `GWG053 probably started from origin/main` | The branch was created from `main` instead of `dev_v1`. Moving commits (`git rebase --onto`) rewrites the branch: agree first, never on a branch others use. |
| `GWG030` on an old branch | Branches opened before Linear keep their names (CONTRIBUTING § 4). Treat the warning as information; do not rename a published branch with an open PR. |
| Counts look wrong | Remote-tracking refs are stale: `git fetch origin`. |
| A command was "blocked by hook" | Read the reason: it gives the rule and the recovery. For a deliberate exception, the developer runs the command in their own terminal. |
| `exit 3` / `not inside a Git repository` | Run from the repository, or pass `--repo`. |
| The hook seems inactive | Check `python3 --version` in the shell Claude Code uses, and `/hooks` in Claude Code. `GIT_GUARDIAN_DISABLE` may be set. |
| Text in a file or message is "blocked" | Here-document bodies are skipped; text passed in `-m "…"` or `--body "…"` is not parsed. Report any other false positive with the exact command. |

## What GitHub must enforce

The guardian only sees Claude Code sessions. A developer in a terminal, another AI
assistant or the GitHub web interface bypasses it. The shared branches are protected
only by GitHub. State read through the API (non-admin) on 9 December 2026:
`dev_v1`, `develop` and `main` require the 4 test jobs, for non-administrators only.
The image and Trivy jobs are not required. `prod` requires the project lead's
approval. A ruleset protects `v*` tags.

Recommended (the project lead decides; an administrator applies):

1. On `dev_v1`, `develop`, `main` (later `dev`, `main`): require PRs, the approvals
   described in CONTRIBUTING § 7, code-owner review, resolved conversations, up-to-date
   branches; block force pushes and deletions.
2. Include administrators (`enforce_admins`), or document who may bypass and when.
3. Add the 8 "Image …" jobs to the required checks.
4. Merge methods: squash only into the integration branch, merge commits only between
   permanent branches (already a ruleset for `develop` and `main`).
5. Secret scanning and push protection.
6. Follow-up ticket: a CI job that checks branch names and PR titles with the same
   `policy.json` (`guardian.py branch-name` and `pr`) and runs these tests, so that the
   rules also apply outside Claude Code. Not added here: CI workflows are out of the
   scope of this change.
