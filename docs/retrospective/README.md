# Retrospective

[`RETROSPECTIVE_BACKLOG.md`](../RETROSPECTIVE_BACKLOG.md) records what the team delivered, why,
and the technical decisions behind it, one short entry per logical work item. It is not a
changelog, a ticket board or a specification: GitHub and Linear hold the tickets, Git every
change, `docs/architecture/` the current design.

| File | Role | Maintained |
|---|---|---|
| [`../RETROSPECTIVE_BACKLOG.md`](../RETROSPECTIVE_BACKLOG.md) | The history | After each substantive task |
| [`OPEN_WORK_INVENTORY.md`](OPEN_WORK_INVENTORY.md) | Open and uncertain work on 9 December 2026 | No: a one-time snapshot |
| [`BOOTSTRAP_REPORT.md`](BOOTSTRAP_REPORT.md) | Sources and coverage of the historical reconstruction | No |
| [`.claude/skills/feature-retrospective/`](../../.claude/skills/feature-retrospective/SKILL.md) | The Claude Code skill, its script and tests | With the code |

## When an entry is written

At the end of a Claude Code session that changed the repository: a feature, a fix, a
security fix, infrastructure, Docker, CI/CD, a significant refactor, a spec or ADR, important
documentation, or maintenance with meaningful changes.

No entry for read-only reviews and audits, questions, brainstorming, a typo, Git-only work
(fetch, pull, merge, branch switch) or changes to the retrospective files themselves.

Without Claude Code, add the entry yourself with the same command (below) before opening the PR.

## How it runs

A skill alone is not reliably invoked, so three documented Claude Code mechanisms work
together:

1. **`AGENTS.md`** (read through `CLAUDE.md`) asks for the skill after substantive work.
2. **A `SessionStart` hook** records the commit where the session started, in
   `.git/feature-retrospective/sessions.json` (outside the working tree, never committed).
3. **A `Stop` hook** runs when Claude is about to finish (the `git-workflow-guardian` hooks run before tool calls, so the two never interact). If the session left substantive
   changes (uncommitted changes, or the developer's own commits made during the session) and
   did not touch the retrospective, it asks Claude once to run the skill or to state that no
   entry is needed. It does not repeat for the same changes, and never fires when
   `stop_hook_active` is set, so it cannot loop.

The hook only decides *whether* to remind: it reads Git, writes nothing in the repository,
calls no model and no network. On any error, or if `python3` is missing, it lets the session end and Claude Code shows a "feature-retrospective … did not run" or "failed" message. Claude writes the
entry itself, from the diff it can see.

A change counts as substantive if it touches files outside `docs/RETROSPECTIVE_BACKLOG.md` and
`docs/retrospective/` and changes more than 2 lines. Commits by other people (a pull or a
merge) and merge commits are ignored.

## Ids and duplicates

Each entry starts with `<!-- retro-id: … -->`:

1. `ISM-<n>`: the Linear task, when there is evidence of it (branch, PR title or body, squash
   commit title).
2. `GH-<n>`: the GitHub issue, when there is no Linear task.
3. `<TYPE>-<yyyymmdd>-<slug>`: work without a ticket, e.g. `MAINT-20261209-docker-cleanup`.

A Linear id and a GitHub issue number are unrelated: ISM-154 is not issue #154. The `upsert`
command finds the entry by id and updates it, appends PR numbers without repeating them, keeps
the date already recorded, and refuses a file where an id appears twice.

## Commands

```bash
S=.claude/skills/feature-retrospective/scripts/retro.py
python3 $S check                      # are the current changes substantive? (read-only)
python3 $S upsert --id ISM-123 --title "Short title" --date 2026-12-09 \
  --field "Type=Feature" --field "Delivered=…" --field "Verification=Tested: …" --add "PR=#456"
python3 $S lint                       # duplicates, length, types, order
python3 $S lint --fix                 # rewrite in canonical order
```

## Historical bootstrap

Done once, on 9 December 2026. Rerun it only when someone explicitly asks:

```bash
python3 $S fetch --out /tmp/retro-data --confirm-bootstrap     # network: all issues and PRs, read-only
python3 $S classify --data /tmp/retro-data                     # delivered / open / closed / uncertain
python3 $S inventory --data /tmp/retro-data --confirm-bootstrap \
  --out docs/retrospective/OPEN_WORK_INVENTORY.md
```

`git fetch` first, so that `origin/dev_v1` and `origin/main` are current: a PR counts as
delivered only if its merge commit is in one of them. Then write or update the entries
with `upsert`. Existing entries keep their id and date, so a rerun adds no duplicate. Update
the figures in `BOOTSTRAP_REPORT.md` by hand.

## Tests

```bash
python3 -m unittest discover -s .claude/skills/feature-retrospective/tests -v
```

They use temporary Git repositories and sample metadata, with no network and no change to
this repository. To test the hook by hand, change a file and pipe a hook payload into it:

```bash
echo '{"session_id":"manual"}' | python3 $S stop-hook   # prints a "block" reminder, once
```

## Disabling it

- For one session or machine: `export FEATURE_RETROSPECTIVE_DISABLE=1` before starting
  Claude Code.
- For everyone: remove the `Stop` hook and the second `SessionStart` hook from
  `.claude/settings.json`, in a PR.
- Hooks can also be turned off in Claude Code with `/hooks`, or with `"disableAllHooks": true`
  in `.claude/settings.local.json` (this turns off the git-workflow-guardian hooks too).

## Limitations

- The hook sees only Git: it cannot tell a large mechanical change from a feature. Claude
  decides, and may answer that no entry is needed.
- One reminder per set of changes: if Claude declines wrongly, nothing insists.
- It works only in Claude Code sessions with `python3` available; other tools follow the
  `AGENTS.md` rule, or nothing.
- Changes made before the session, and still uncommitted, count as session work.
- Linear is not read: ids come from Git and GitHub only.
- Entries before October 2026 come from PR descriptions and commit titles, without tickets or
  CI (see the [bootstrap report](BOOTSTRAP_REPORT.md)).
