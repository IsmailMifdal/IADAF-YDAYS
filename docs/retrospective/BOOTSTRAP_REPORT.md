# Retrospective bootstrap report

One-time reconstruction of the project history into the
[retrospective backlog](../RETROSPECTIVE_BACKLOG.md), done on **9 December 2026** when the
`feature-retrospective` skill was added. Normal sessions never run it again; see
[README.md](README.md#historical-bootstrap) to rerun it on request.

## Sources

| Source | Access | What was read |
|---|---|---|
| GitHub issues, [IsmailMifdal/IADAF-YDAYS](https://github.com/IsmailMifdal/IADAF-YDAYS/issues?q=is%3Aissue) | `gh` CLI, authenticated, read-only | All pages of the REST API (`state=all`, 100 per page) |
| GitHub pull requests | `gh` GraphQL, read-only | All pages: state, dates, branches, merge commit, closing references, CI state of the last commit, body |
| PR discussions and issue timelines | `gh` REST, read-only | Bodies of the merged work PRs (synchronisation PRs have none); comments and cross-references of 14 closed issues |
| Git history | local clone, `origin/dev_v1` and `origin/main` | First-parent history of `dev_v1`, commits inside PR #30, direct commits without a PR, squash commit titles (Linear ids) |
| Milestones, releases, tags | GitHub API, `git tag` | None exist: entries are grouped by month instead |
| Project documents | `docs/equipe/ORGANISATION.md`, `CONTRIBUTING.md`, `docs/architecture/` | Team, conventions, ADRs |
| Linear | **not accessible** | Linear ids come only from PR titles, PR bodies (`Fixes ISM-<n>`), branch names and squash commit titles |

## Figures

| | Count |
|---|---|
| Issues inspected | 155 (137 open, 1 reopened, 12 closed as completed, 3 not planned, 2 duplicates) |
| Pull requests inspected | 49 (39 merged, 7 open, 3 closed without merge) |
| Merged PRs that are branch synchronisations (`code` ↔ `main`) | 5: #3, #6, #9, #24, #25 |
| Logical PR work items, by head branch | 39: 26 delivered, 9 open, 4 closed without delivery |
| Work delivered without a PR (direct commits on `main`) | 6 |
| **Retrospective entries generated** | **30**: 29 delivered, 1 in progress (#207) |
| Open or uncertain items listed in the [inventory](OPEN_WORK_INVENTORY.md) | 147: 139 open issues, 2 uncertain issues, 6 open PRs with no listed issue |
| Closed without delivery | 4 PRs (#17, #19 merged empty, #22, #36) and 5 issues (#40, #43, #44, #69, #188) |
| CI state of merged PRs | 26 with no CI run recorded (before October 2026), 10 success, 3 failure (#30, #64, #71) |

Issue and PR numbers run up to 210. Numbers 32, 37, 38, 39, 47 and 68 return nothing:
deleted or transferred items, which cannot be inspected.

## Duplicates resolved

- **Same branch merged twice** (into `main` and into the `code` branch): #1 and #2, #4 and #8,
  #5 and #7, #16 and #26, #21 and #23. Each pair is one entry.
- **One feature, four PRs**: Keycloak and OAuth2 (#12, #13, #15, #16): one entry, as #12
  announced phase 1 of a single integration.
- **Two tickets, one PR**: ISM-9 and ISM-10 (#33, #35) delivered by #34; #36, which covered #35,
  was closed in favour of #34.
- **Duplicate issue**: #40 was closed as a duplicate of #65 (PR #71).

## Ticket mapping

A Linear id was used only with evidence: the PR title, its squash commit title in `dev_v1`
(`(ISM-23) (#140)`, `(ISM-38) (#141)`), or the PR body (`Closes ISM-13` in #64,
`Issue: #152 (Linear ISM-116)` in #153). ISM-115 and GitHub #150 share the same title, with no
link recorded. Numbers do not match: ISM-154 (PR #203) is not issue #154, and ISM-13 is issue #42.

## Coverage limitations

- **Linear was not read**: Linear tasks without a GitHub trace are missing, and the
  completion dates come from GitHub.
- **Before October 2026**, PRs were written by the GitHub Copilot coding agent or pushed
  directly, without tickets or CI. Their entries rely on PR descriptions and commit titles; the
  code of each PR was not reread line by line.
- **PR #30** (24 commits, 340 files) is summarised as one entry from its commit titles.
- **Closed issues #154 and #197** have no linked merged PR: they are listed as uncertain.
  Issues #181 and #183 have stacked PRs (#191, #196, #203, #204) that are not in `dev_v1` yet.
- **No test was rerun** for past work. Only CI states recorded on GitHub are reported.
- **Snapshot**: issue #210 was created during the bootstrap. Later changes on GitHub are not
  reflected here.
