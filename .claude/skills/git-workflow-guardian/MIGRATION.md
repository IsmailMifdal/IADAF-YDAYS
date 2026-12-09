# Migration from `dev_v1` / `develop` / `main` to `dev` / `main`

> **Proposal awaiting approval.** Nothing below has been done. The guardian keeps the
> `current` policy active and never creates, renames, deletes or pushes a shared
> branch. Every step is manual, run by an administrator of the repository after the
> project lead's decision.

## 1. Where we are

Run `python3 .claude/skills/git-workflow-guardian/scripts/guardian.py migration` for
the live state. On 9 December 2026 (local refs, last fetched the same day):

| Branch | Role today | Commit | In the target |
|---|---|---|---|
| `dev_v1` | Integration, **default branch**, squash merges | `c0c70d8` | becomes `dev` |
| `develop` | Staging: every push deploys the `staging` server | `f3e7328` | removed (see § 2) |
| `main` | Production: every push deploys `prod` after approval | `f3e7328` | unchanged |
| `dev` | — | absent | integration, default branch |

`develop` and `main` are identical. `dev_v1` is 6 commits ahead of both, and contains
everything in them. There are 6 open PRs into `dev_v1`.

Differences in the documentation, to fix in the migration PR:

- `DEPLOYMENT.md` § 8 writes work branches as `<type>/<n°>-<sujet>` and
  `hotfix/<n°>-<sujet>`. `CONTRIBUTING.md` § 4 and `AGENTS.md` use
  `<type>/ism-<n>-<slug>`. The guardian follows CONTRIBUTING.
- `DEPLOYMENT.md` § 8 says PRs into `dev_v1` and `develop` need a team member's
  approval. `CONTRIBUTING.md` § 7 says `dev_v1` needs two approvals (a teammate, then
  the project lead), and `develop` and `main` need the project lead's. The visible
  ruleset on `develop` and `main` requires 0 approvals; the classic protection may
  require more, but only an administrator can read it.
- The local `origin/HEAD` of some clones still points to `main` or `develop`, while
  GitHub's default branch is `dev_v1`. `git remote set-head origin --auto` fixes a
  clone (network).

## 2. Decisions to take first

| # | Decision | Why it matters |
|---|---|---|
| M1 | Approve the target convention (project lead, then the team) | It changes everyone's daily commands |
| M2 | **What replaces `develop` for the staging server**: deploy `dev` to staging on every merge, deploy release candidates only (`v*-rc*` tags), or drop staging | `ci.yml` and `deploy.yml` deploy `develop` to `staging` today; the `staging` environment accepts only `develop` and `v*` |
| M3 | Task numbers in branch names: optional (proposal) or required | Linear links branches to tasks automatically only when the name contains the ID |
| M4 | Merge methods: squash into `dev`; merge commit `dev → main` | Squashing between permanent branches makes them diverge |
| M5 | Migration date: right after a release, when `dev_v1`, `develop` and `main` are aligned | No commit is left behind |

## 3. Steps

Each step names who runs it. The commands are for reference; none is run by the
guardian.

### Step 1 — Align the branches (release lead)

Finish the current release cycle so that `main` contains everything that must ship,
and `dev_v1` contains `main`:

```bash
git fetch origin --prune
git merge-base --is-ancestor origin/main origin/dev_v1 && echo "dev_v1 contains main"
git merge-base --is-ancestor origin/develop origin/dev_v1 && echo "dev_v1 contains develop"
```

Both must print. Otherwise, back-merge `main` into `develop`, then `develop` into
`dev_v1` (PRs, merge commits), as for a hotfix.

### Step 2 — Freeze (project lead)

Announce the window. No merge into `dev_v1` or `develop` until step 6. Open PRs stay
open: they will be retargeted, not recreated.

### Step 3 — Create `dev` from `dev_v1` (administrator)

```bash
git fetch origin
git push origin origin/dev_v1:refs/heads/dev
```

No history is rewritten: `dev` starts as the exact commit of `dev_v1`, so every open
branch is already based on it.

### Step 4 — Protect `dev` and update the GitHub settings (administrator)

1. Copy the protection of `dev_v1` to `dev`: required PR, approvals, code-owner
   review, required checks (add the "Image …" jobs), conversations resolved, no force
   push, no deletion.
2. Add `dev` to the ruleset "develop et main : merge commits seulement" only if `dev`
   should accept merge commits. Integration stays squash-only (M4).
3. Make `dev` the default branch:
   `gh api -X PATCH repos/IsmailMifdal/IADAF-YDAYS -f default_branch=dev`.
4. Environment `staging`: change the deployment branch policy from `develop` to the
   choice made in M2.
5. Linear: update the branch-name format and the "merged into" automation if they
   name `dev_v1`.

### Step 5 — Retarget the open PRs (administrator or each author)

```bash
gh pr list --base dev_v1 --state open --json number --jq '.[].number' |
  while read -r n; do gh pr edit "$n" --base dev; done
```

Review the list before running the loop. Retargeting does not change the commits.

### Step 6 — One PR that switches the convention (DevOps, reviewed as usual)

A single PR into `dev`, so that the rules never disagree:

- `.claude/skills/git-workflow-guardian/policy.json`: `"active_policy": "target"`,
  and the decisions M2 and M3;
- `.github/workflows/ci.yml`: `push.branches` `[dev, main]`; publish and deploy
  staging according to M2;
- `.github/workflows/deploy.yml`: comments and the `staging` reference;
- `CONTRIBUTING.md` § 4, § 6, § 7 and "Releases"; `AGENTS.md`; `DEPLOYMENT.md` § 8;
  `README.md`; `.github/copilot-instructions.md`; `docs/equipe/ORGANISATION.md`;
  `.github/pull_request_template.md` if needed.

Check before merging:

```bash
python3 -m unittest discover -s .claude/skills/git-workflow-guardian/tests
python3 .claude/skills/git-workflow-guardian/scripts/guardian.py migration
```

### Step 7 — Tell every developer (project lead)

Each developer runs, in their clone:

```bash
git fetch origin --prune
git remote set-head origin --auto     # origin/HEAD -> dev
git switch dev                        # creates the local dev that tracks origin/dev
```

For each branch they are working on:

```bash
git switch <branch>
git merge origin/dev                  # usually a no-op: dev == old dev_v1
```

Work in progress is not touched. Never delete the local `dev_v1` while a branch still
points at commits you have not pushed.

### Step 8 — Retire `dev_v1` and `develop` (administrator, two sprints later)

1. Lock both branches (branch protection "Lock branch") as soon as step 6 is merged.
2. Two sprints later, if nothing depends on them, tag their last commit
   (`archive/dev_v1`, `archive/develop`) and delete them. Each deletion needs the
   project lead's approval.

## 4. Rollback

Until step 8, everything is reversible. Set the default branch back to `dev_v1`,
retarget the PRs to `dev_v1`, revert the PR of step 6 (`active_policy` goes back to
`current`), and delete `dev` once its commits are merged into `dev_v1`.

## 5. Checklist

- [ ] M1 to M5 decided and written in the Linear task
- [ ] Step 1: `dev_v1` contains `develop` and `main`
- [ ] Step 3: `dev` created at the same commit as `dev_v1`
- [ ] Step 4: `dev` protected, default branch, `staging` environment updated
- [ ] Step 5: no PR left on `dev_v1`
- [ ] Step 6: PR merged, CI green on `dev`, `guardian.py migration` reports no gap
- [ ] Step 7: announced, team confirmed
- [ ] Step 8: `dev_v1` and `develop` locked, archived later
