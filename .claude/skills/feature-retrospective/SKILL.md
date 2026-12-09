---
name: feature-retrospective
description: Records completed IADAF development work in docs/RETROSPECTIVE_BACKLOG.md, one concise entry per logical work item (Linear task, GitHub issue or untracked work). Use before the final report of any session that changed the repository substantively (feature, fix, security fix, infrastructure, Docker, CI/CD, significant refactor, spec, important documentation, maintenance), or when the Stop hook asks for it. Do not use for read-only reviews, questions, brainstorming, trivial typos, or Git-only work (fetch, pull, merge, branch switch). Also use, only on explicit request, to rerun the historical bootstrap from GitHub.
allowed-tools: Bash(python3 .claude/skills/feature-retrospective/scripts/retro.py *), Bash(git status *), Bash(git diff *), Bash(git log *), Bash(git branch *), Bash(git rev-parse *)
---

# Feature retrospective

Keep `docs/RETROSPECTIVE_BACKLOG.md` a short, true history: what was delivered, why, and
which decisions were made. Details for humans are in
[docs/retrospective/README.md](../../../docs/retrospective/README.md).

Never commit, push, merge, create or switch branches for the retrospective. The entry is part
of the working tree, so the developer commits it with the rest of the task.

## 1. Decide whether this session needs an entry

Look at what actually changed:

```bash
git status --short
git diff --stat HEAD
python3 .claude/skills/feature-retrospective/scripts/retro.py check   # read-only
```

**Write or update an entry** for a feature, fix, security fix, infrastructure, Docker or
CI/CD change, significant refactor, spec or ADR, important documentation, or maintenance with
meaningful repository changes.

**Skip it**, and say so in one line, for read-only audits and reviews, questions,
brainstorming, a trivial typo, Git-only operations (fetch, pull, merge, branch switch), or
changes limited to `docs/RETROSPECTIVE_BACKLOG.md` and `docs/retrospective/`.

## 2. Find the canonical id

In this order, with evidence only (branch name, PR title or body, commit titles, the user):

1. The Linear task: `ISM-<n>`, from the branch `<type>/ism-<n>-<slug>` or the PR title.
2. The GitHub issue: `GH-<n>`, when there is no Linear task.
3. Otherwise a fallback: `<TYPE>-<yyyymmdd>-<slug>`, with TYPE in FEAT, FIX, SEC, INFRA,
   DOC, REFACTOR, MAINT or SPEC, the date of the work and up to 5 words.

`ISM-123` is **not** GitHub issue `#123`: never derive one from the other.

Then search for an existing entry: `grep -n "retro-id: <id>" docs/RETROSPECTIVE_BACKLOG.md`.
Use the id already there if the work continues an earlier task. Never create a second entry for
the same task, and never merge unrelated tasks because they were done the same day.

## 3. Write the entry

Use `upsert`, never hand-edit the order: it validates the entry, keeps one entry per id,
keeps the date already recorded, and sorts by date.

```bash
python3 .claude/skills/feature-retrospective/scripts/retro.py upsert --id ISM-123 \
  --title "Short title" --date 2026-12-09 \
  --field "Type=Feature" --field "Issue=ISM-123 / GitHub #456" \
  --field "Goal=Why the work was needed." \
  --field "Delivered=What now exists, in one sentence." \
  --field "Decisions=Durable choices and their reason; reversals of earlier entries." \
  --field "Verification=Tested: <command> passed." \
  --add "PR=#789"
```

- **Fields**, in this order, each on one line: Status, Type, Issue, PR, Goal, Brief,
  Delivered, Decisions, Verification, Follow-up. Omit what you cannot establish. At most
  15 non-empty lines per entry, preferably 8 to 12.
- **Type**: Feature, Spec, Maintenance, Infrastructure, Fix, Security, Documentation or
  Refactor.
- **Status**: only for unfinished work, e.g. `In progress: PR #209 open` or
  `Partially implemented: upload done, OCR not started`. Update the same entry later;
  remove the status with `--field "Status="` once the work is merged.
- **Date**: the date of the work (the PR merge date once merged). An existing date is kept;
  `--set-date` moves it, only when the recorded one is wrong.
- **PR**: use `--add`, which appends without duplicates, so several PRs enrich one entry.
- **Verification**: say exactly what was run and what was not: "Tested: `pytest -q`
  passed", "CI result verified: success", "Static review only", "Not tested",
  "Runtime verification unavailable". Never claim a test, CI result, deployment or PR
  number that you did not see.
- **Decisions**: keep earlier decisions in their entries; when this work reverses one,
  say so here ("Reverses …").
- Never write secrets, credentials, personal data or real user data.

## 4. Check and report

```bash
python3 .claude/skills/feature-retrospective/scripts/retro.py lint
git diff --check
```

In the final report, add one line: the entry id and whether it was created or updated, or
why no entry was needed.

## Historical bootstrap: only on explicit request

The history up to 9 December 2026 is already reconstructed
([report](../../../docs/retrospective/BOOTSTRAP_REPORT.md)). Never rerun it during normal work.
If a developer explicitly asks for it, follow
[README § Historical bootstrap](../../../docs/retrospective/README.md#historical-bootstrap):
`fetch` and `inventory` require `--confirm-bootstrap`, and `fetch` uses the network.
