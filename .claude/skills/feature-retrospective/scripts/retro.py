#!/usr/bin/env python3
"""Deterministic helpers for the feature-retrospective skill (IADAF).

The model writes the content of an entry; this script keeps the file in shape:

  upsert        create or update one entry, keyed by its canonical id
  lint          check the backlog: duplicates, entry length, dates, order
  check         say whether the working tree holds substantive changes
  fetch         download GitHub issues and pull requests (network, bootstrap only)
  classify      sort tickets into delivered / closed without delivery / open / uncertain
  inventory     write the open-work inventory from a classification (bootstrap only)
  session-start hook: remember HEAD when a Claude Code session starts
  stop-hook     hook: ask Claude once to update the retrospective after real changes

Standard library only, Python 3.8+. Nothing here commits, pushes or switches branches.
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys

BACKLOG = "docs/RETROSPECTIVE_BACKLOG.md"
RETRO_PATHS = (BACKLOG, "docs/retrospective/")
FIELDS = ("Status", "Type", "Issue", "PR", "Goal", "Brief", "Delivered",
          "Decisions", "Verification", "Follow-up")
TYPES = ("Feature", "Spec", "Maintenance", "Infrastructure", "Fix", "Security",
         "Documentation", "Refactor")
MAX_LINES = 15
TRIVIAL_LINES = 2          # a change of at most this many lines counts as a typo
LONG_LIVED = {"main", "dev_v1", "develop", "dev", "code"}
MARKER = re.compile(r"^<!-- retro-id: (\S+) -->$")
HEADING = re.compile(r"^### (\d{4}-\d{2}-\d{2}|Date unknown) — (.+)$")
FIELD = re.compile(r"^- ([A-Za-z-]+): (.+)$")
ID_RE = re.compile(r"^(ISM-\d+|GH-\d+|[A-Z]+-\d{8}-[a-z0-9-]+)$")
DISABLE_ENV = "FEATURE_RETROSPECTIVE_DISABLE"


class RetroError(Exception):
    pass


# --------------------------------------------------------------------------- backlog

def heading_label(entry_id, title):
    if entry_id.startswith("ISM-"):
        return f"{entry_id} {title}"
    if entry_id.startswith("GH-"):
        return f"#{entry_id[3:]} {title}"
    return title


def strip_label(entry_id, label):
    for prefix in (entry_id + " ", "#" + entry_id[3:] + " "):
        if label.startswith(prefix):
            return label[len(prefix):]
    return label


def parse_backlog(text):
    """Return (header, entries). Entries are dicts: id, date, title, fields."""
    lines = text.splitlines()
    header, i = [], 0
    while i < len(lines) and not (lines[i].startswith("## ") or MARKER.match(lines[i])):
        header.append(lines[i])
        i += 1
    entries, current = [], None
    for n, line in enumerate(lines[i:], start=i + 1):
        m = MARKER.match(line)
        if m:
            current = {"id": m.group(1), "date": None, "title": None, "fields": {}, "line": n}
            entries.append(current)
            continue
        if current is not None and line.strip() and not line.startswith("## "):
            current["raw"] = current.get("raw", 0) + 1
        if current is None or not line.strip() or line.startswith("## "):
            if line.startswith("## "):
                current = None
            continue
        h = HEADING.match(line)
        if h and current["title"] is None:
            current["date"] = None if h.group(1) == "Date unknown" else h.group(1)
            current["title"] = strip_label(current["id"], h.group(2))
            continue
        f = FIELD.match(line)
        if f and current["title"] is not None and f.group(1) not in current["fields"]:
            current["fields"][f.group(1)] = f.group(2).strip()
            continue
        current.setdefault("extra", []).append(line)
    return "\n".join(header).rstrip() + "\n", entries


def render_entry(e):
    out = [f"<!-- retro-id: {e['id']} -->",
           f"### {e['date'] or 'Date unknown'} — {heading_label(e['id'], e['title'])}", ""]
    for name in FIELDS:
        if e["fields"].get(name):
            out.append(f"- {name}: {e['fields'][name]}")
    for name, value in e["fields"].items():
        if name not in FIELDS and value:
            out.append(f"- {name}: {value}")
    out.extend(e.get("extra", []))
    return out


def section_of(date):
    if not date:
        return "Undated"
    d = dt.date.fromisoformat(date)
    return d.strftime("%B %Y")


def sort_key(e):
    """Oldest first; same day: lowest PR number first, then id; undated last."""
    first_pr = re.search(r"#(\d+)", e["fields"].get("PR", ""))
    return (e["date"] is None, e["date"] or "", int(first_pr.group(1)) if first_pr else 10 ** 9, e["id"])


def render_backlog(header, entries):
    out = [header.rstrip(), ""]
    section = object()
    for e in sorted(entries, key=sort_key):
        if section_of(e["date"]) != section:
            section = section_of(e["date"])
            out += [f"## {section}", ""]
        out += render_entry(e) + [""]
    return "\n".join(out).rstrip() + "\n"


def entry_lines(e):
    return sum(1 for line in render_entry(e)[1:] if line.strip())


def validate_entry(e):
    problems = []
    if not ID_RE.match(e["id"]):
        problems.append(f"{e['id']}: id must be ISM-<n>, GH-<n> or <TYPE>-<yyyymmdd>-<slug>")
    if not e.get("title"):
        problems.append(f"{e['id']}: missing heading")
    if e.get("date"):
        try:
            dt.date.fromisoformat(e["date"])
        except ValueError:
            problems.append(f"{e['id']}: bad date {e['date']!r}")
    kind = e["fields"].get("Type")
    if kind not in TYPES:
        problems.append(f"{e['id']}: Type must be one of {', '.join(TYPES)} (got {kind!r})")
    for name in e["fields"]:
        if name not in FIELDS:
            problems.append(f"{e['id']}: unknown field {name!r}")
    if e.get("extra"):
        problems.append(f"{e['id']}: lines outside '- Field: value' form")
    n = max(entry_lines(e), e.get("raw", 0))
    if n > MAX_LINES:
        problems.append(f"{e['id']}: {n} non-empty lines, the maximum is {MAX_LINES}")
    return problems


def lint(text):
    _, entries = parse_backlog(text)
    problems, seen = [], {}
    for e in entries:
        if e["id"] in seen:
            problems.append(f"{e['id']}: duplicate entry (lines {seen[e['id']]} and {e['line']})")
        seen.setdefault(e["id"], e["line"])
        problems += validate_entry(e)
    keys = [sort_key(e) for e in entries]
    if keys != sorted(keys):
        problems.append("entries are not in chronological order (run upsert or lint --fix)")
    return problems


def merge_list(old, new):
    items = [x.strip() for x in (old or "").split(",") if x.strip()]
    for x in new.split(","):
        if x.strip() and x.strip() not in items:
            items.append(x.strip())
    return ", ".join(items)


def upsert(text, entry_id, title=None, date=None, set_date=False, fields=(), adds=()):
    """Create or update one entry. Returns (new_text, 'created'|'updated'|'unchanged')."""
    header, entries = parse_backlog(text)
    found = [e for e in entries if e["id"] == entry_id]
    if len(found) > 1:
        raise RetroError(f"{entry_id} appears {len(found)} times: fix the duplicate first")
    if found:
        e, action = found[0], "updated"
        if title:
            e["title"] = title
        if date and (set_date or not e["date"]):   # never move a recorded date silently
            e["date"] = None if date == "unknown" else date
    else:
        if not title:
            raise RetroError("a new entry needs --title")
        e = {"id": entry_id, "title": title, "fields": {},
             "date": None if date in (None, "unknown") else date}
        entries.append(e)
        action = "created"
    for name, value in fields:
        if value:
            e["fields"][name] = value
        else:
            e["fields"].pop(name, None)
    for name, value in adds:
        e["fields"][name] = merge_list(e["fields"].get(name), value)
    problems = validate_entry(e)
    if problems:
        raise RetroError("; ".join(problems))
    new = render_backlog(header, entries)
    if new == text:
        action = "unchanged"
    return new, action


def pairs(values):
    out = []
    for v in values or ():
        if "=" not in v:
            raise RetroError(f"expected Field=value, got {v!r}")
        name, value = v.split("=", 1)
        if name not in FIELDS:
            raise RetroError(f"unknown field {name!r}; fields: {', '.join(FIELDS)}")
        out.append((name, value.strip()))
    return out


# --------------------------------------------------------------------------- git

def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if check and r.returncode:
        raise RetroError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def is_retro_path(path):
    return path == BACKLOG or path.startswith("docs/retrospective/")


def working_changes(repo):
    """Changed paths (tracked diff against HEAD, plus untracked) and changed line count."""
    paths, lines = set(), 0
    has_head = subprocess.run(["git", "-C", repo, "rev-parse", "-q", "--verify", "HEAD"],
                              capture_output=True).returncode == 0
    if has_head:
        for row in git(repo, "diff", "HEAD", "--numstat", "-z", "--no-renames").split("\0"):
            parts = row.split("\t")
            if len(parts) == 3:
                paths.add(parts[2])
                lines += sum(int(x) if x.isdigit() else 50 for x in parts[:2])
    for p in git(repo, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
        if p:
            paths.add(p)
            lines += 50  # an untracked file is never a typo fix
    return paths, lines


def session_commits(repo, state):
    """Non-merge commits made by the local user since the session started."""
    if not state or not state.get("head"):
        return []
    email = git(repo, "config", "user.email", check=False).strip()
    out = git(repo, "log", "--no-merges", "--format=%H%x09%ae%x09%ct",
              f"{state['head']}..HEAD", check=False)
    commits = []
    for row in out.splitlines():
        sha, author, when = row.split("\t")
        if author == email and int(when) >= int(state.get("time", 0)):
            commits.append(sha)
    return commits


def commit_changes(repo, commits):
    paths, lines = set(), 0
    for sha in commits:
        for row in git(repo, "show", "--numstat", "--format=", "--no-renames", sha).splitlines():
            parts = row.split("\t")
            if len(parts) == 3:
                paths.add(parts[2])
                lines += sum(int(x) if x.isdigit() else 50 for x in parts[:2])
    return paths, lines


def assess(repo, state=None):
    """Decide whether the work so far deserves a retrospective check."""
    wt_paths, wt_lines = working_changes(repo)
    commits = session_commits(repo, state)
    c_paths, c_lines = commit_changes(repo, commits)
    paths = wt_paths | c_paths
    work = sorted(p for p in paths if not is_retro_path(p))
    retro_touched = any(is_retro_path(p) for p in paths)
    substantive = bool(work) and (wt_lines + c_lines) > TRIVIAL_LINES
    digest = hashlib.sha256()
    for p in work:
        full = os.path.join(repo, p)
        blob = git(repo, "hash-object", "--", p, check=False).strip() if os.path.isfile(full) else "deleted"
        digest.update(f"{p}\0{blob}\n".encode())
    digest.update(" ".join(commits).encode())
    return {"substantive": substantive, "files": work, "commits": commits,
            "retro_touched": retro_touched, "fingerprint": digest.hexdigest()[:16]}


# --------------------------------------------------------------------------- hooks

def state_file(repo):
    common = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return os.path.join(common, "feature-retrospective", "sessions.json")


def load_state(repo):
    try:
        with open(state_file(repo)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(repo, data):
    path = state_file(repo)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cutoff = dt.datetime.now().timestamp() - 30 * 86400
    data = {k: v for k, v in data.items() if v.get("time", 0) >= cutoff}
    with open(path, "w") as f:
        json.dump(data, f, indent=1, sort_keys=True)


def read_hook_input():
    try:
        return json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return {}


def hook_session_start(repo, payload, now=None):
    sid = payload.get("session_id") or "default"
    head = git(repo, "rev-parse", "-q", "--verify", "HEAD", check=False).strip()
    data = load_state(repo)
    if payload.get("source") in ("resume", "compact") and sid in data:
        return  # keep the original starting point
    data[sid] = {"head": head, "time": int(now if now is not None else dt.datetime.now().timestamp()),
                 "reminded": []}
    save_state(repo, data)


def hook_stop(repo, payload):
    """Return the hook JSON (dict) or None to let Claude stop."""
    if os.environ.get(DISABLE_ENV) == "1" or payload.get("stop_hook_active"):
        return None
    sid = payload.get("session_id") or "default"
    data = load_state(repo)
    state = data.get(sid)
    result = assess(repo, state)
    if not result["substantive"] or result["retro_touched"]:
        return None
    if state is None:
        state = data[sid] = {"head": None, "time": int(dt.datetime.now().timestamp()), "reminded": []}
    if result["fingerprint"] in state.get("reminded", []):
        return None
    state.setdefault("reminded", []).append(result["fingerprint"])
    save_state(repo, data)
    shown = ", ".join(result["files"][:8]) + (" …" if len(result["files"]) > 8 else "")
    reason = (
        "feature-retrospective: this session changed the repository (" + shown + "). "
        "Before your final report, follow the feature-retrospective skill: if this is "
        "substantive work (feature, fix, security, infrastructure, CI, refactor, spec or "
        "important docs), update or create its entry in docs/RETROSPECTIVE_BACKLOG.md; "
        "if it is read-only, Git-only, a trivial typo or otherwise not worth an entry, "
        "say so in one line and stop. This reminder is not repeated for the same changes.")
    return {"decision": "block", "reason": reason}


# --------------------------------------------------------------------------- GitHub history

PR_QUERY = """query($owner:String!,$name:String!,$endCursor:String){repository(owner:$owner,name:$name){
pullRequests(first:50,after:$endCursor){pageInfo{hasNextPage endCursor} nodes{number title state
body createdAt mergedAt closedAt baseRefName headRefName url changedFiles mergeCommit{oid}
closingIssuesReferences(first:20){nodes{number}}
commits(last:1){nodes{commit{statusCheckRollup{state}}}}}}}}"""


def gh_lines(args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode:
        raise RetroError(f"gh {' '.join(args[:2])}: {r.stderr.strip()}")
    return [json.loads(line) for line in r.stdout.splitlines() if line.strip()]


def fetch(repo_slug, out_dir):
    """Download every issue and PR (all pages). Network; used by the bootstrap only."""
    owner, name = repo_slug.split("/")
    issues = gh_lines(["api", "--paginate", f"repos/{repo_slug}/issues?state=all&per_page=100",
                       "--jq", ".[] | select(.pull_request == null) | {number, title, state, "
                       "state_reason, created_at, closed_at, url: .html_url}"])
    prs = gh_lines(["api", "graphql", "--paginate", "-f", f"query={PR_QUERY}",
                    "-F", f"owner={owner}", "-F", f"name={name}", "--jq",
                    ".data.repository.pullRequests.nodes[] | {number, title, state, "
                    "merged_at: .mergedAt, closed_at: .closedAt, created_at: .createdAt, "
                    "base: .baseRefName, head: .headRefName, url, changed_files: .changedFiles, "
                    "merge_commit: .mergeCommit.oid, closes: [.closingIssuesReferences.nodes[].number], "
                    "ci: (.commits.nodes[0].commit.statusCheckRollup.state // null), "
                    "body_tickets: [(.body // \"\") | scan(\"(?i)(?:fixes|closes|resolves) (ISM-[0-9]+)\") | .[0] | ascii_upcase], "
                    "body_issues: [(.body // \"\") | scan(\"(?i)issue: #([0-9]+)\") | .[0] | tonumber]}"])
    os.makedirs(out_dir, exist_ok=True)
    for fname, rows in (("issues.json", issues), ("prs.json", prs)):
        with open(os.path.join(out_dir, fname), "w") as f:
            json.dump(sorted(rows, key=lambda r: r["number"]), f, indent=1)
    return len(issues), len(prs)


def norm_title(title):
    t = re.sub(r"\s*\((ISM-\d+|#\d+)\)\s*$", "", title or "", flags=re.I)
    return re.sub(r"\s+", " ", t).strip().lower()


def ticket_of(prs, completed=(), subject=lambda sha: ""):
    """Canonical id: Linear id (PR title, squash commit, PR body, branch), then issue, then fallback."""
    ordered = sorted(prs, key=lambda p: p["number"])
    for text in ([p.get("title") for p in ordered] +
                 [subject(p["merge_commit"]) for p in ordered if p.get("merge_commit")]):
        m = re.search(r"\((ISM-\d+)\)(?:\s*\(#\d+\))?\s*$", text or "", re.I)
        if m:
            return m.group(1).upper()
    for p in ordered:
        if p.get("body_tickets"):
            return p["body_tickets"][0]
    for p in prs:
        m = re.search(r"(?:^|/)ism-(\d+)\b", p.get("head") or "", re.I)
        if m:
            return f"ISM-{m.group(1)}"
    closes = sorted({n for p in prs for n in (p.get("closes") or []) + (p.get("body_issues") or [])},
                    key=lambda n: (n not in completed, n))
    if closes:
        return f"GH-{closes[0]}"  # prefer an issue closed as completed over a duplicate
    p = min(prs, key=lambda p: p["number"])
    kind = {"feat": "FEAT", "fix": "FIX", "docs": "DOC", "refactor": "REFACTOR", "chore": "MAINT",
            "ci": "INFRA", "build": "INFRA", "perf": "FIX", "test": "MAINT"}
    prefix = re.match(r"^(\w+)", p.get("title") or "")
    kind.update({"implement": "FEAT", "add": "FEAT", "create": "FEAT", "configure": "INFRA",
                 "complete": "MAINT"})
    tag = kind.get((prefix.group(1).lower() if prefix else ""), "ADD")
    day = (p.get("merged_at") or p.get("created_at") or "00000000")[:10].replace("-", "")
    slug = re.sub(r"[^a-z0-9]+", "-", (p.get("head") or "").split("/")[-1].lower()).strip("-")
    return f"{tag}-{day}-{'-'.join(slug.split('-')[:5]) or 'work'}"


def classify(issues, prs, reachable, subject=lambda sha: ""):
    """Classify work. reachable(sha) -> True/False/None (None: cannot tell);
    subject(sha) -> the commit subject, where a squash merge may carry the Linear id."""
    groups = {}
    sync = []
    for p in prs:
        if (p.get("head") or "") in LONG_LIVED:
            sync.append(p["number"])
            continue
        groups.setdefault(p.get("head") or f"pr-{p['number']}", []).append(p)

    def pr_status(p):
        if p.get("state") == "OPEN":
            return "open"
        if p.get("state") != "MERGED":
            return "closed"
        if not p.get("changed_files"):
            return "empty" if p.get("changed_files") == 0 else "uncertain"
        if not p.get("merge_commit"):
            return "uncertain"
        hit = reachable(p["merge_commit"])
        if hit is None and (p.get("base") or "") not in LONG_LIVED:
            return "open"  # merged into another work branch, which is not delivered yet
        return {True: "delivered", False: "open", None: "uncertain"}[hit]

    completed = {i["number"] for i in issues if i.get("state_reason") == "completed"}
    items = []
    for head, members in groups.items():
        states = {pr_status(p) for p in members}
        status = ("delivered" if "delivered" in states else "open" if "open" in states
                  else "uncertain" if "uncertain" in states else "closed-without-delivery")
        dates = sorted(p["merged_at"] for p in members if pr_status(p) == "delivered" and p.get("merged_at"))
        items.append({"id": ticket_of(members, completed, subject), "status": status, "head": head,
                      "prs": sorted(p["number"] for p in members),
                      "title": min(members, key=lambda p: p["number"]).get("title") or "Untitled",
                      "date": dates[0][:10] if dates else None,
                      "closes": sorted({n for p in members
                                        for n in (p.get("closes") or []) + (p.get("body_issues") or [])})})
    by_issue = {}
    for it in items:
        for n in it["closes"]:
            by_issue.setdefault(n, []).append(it)
    by_title = {}
    for it in items:
        for p in groups[it["head"]]:
            if p.get("title"):
                by_title.setdefault(norm_title(p["title"]), []).append(it)
    out_issues = []
    for i in issues:
        linked, evidence = by_issue.get(i["number"], []), "closing reference"
        if not linked and norm_title((i.get("title") or "")) in by_title:
            linked, evidence = by_title[norm_title((i.get("title") or ""))], "same title"
        delivered = [it for it in linked if it["status"] == "delivered"]
        if i.get("state") == "open":
            status, reason = "open", "issue still open"
        elif i.get("state_reason") in ("not_planned", "duplicate"):
            status, reason = "closed-without-delivery", f"closed as {i['state_reason']}"
        elif delivered:
            status, reason = "delivered", f"delivered by PR {', '.join('#%d' % n for it in delivered for n in it['prs'])} ({evidence})"
        elif any(it["status"] == "open" for it in linked):
            status, reason = "open", "closed, but its pull request is not in dev_v1 or main yet"
        else:
            status, reason = "uncertain", "closed as completed, no merged pull request links to it"
        out_issues.append({"number": i["number"], "title": (i.get("title") or ""), "status": status,
                           "reason": reason, "url": i.get("url"),
                           "prs": sorted({n for it in linked for n in it["prs"]})})
    return {"items": sorted(items, key=lambda it: it["prs"][0]), "issues": out_issues,
            "sync_prs": sorted(sync)}


def git_reachable(repo, refs):
    def check(sha):
        if subprocess.run(["git", "-C", repo, "cat-file", "-e", sha + "^{commit}"],
                          capture_output=True).returncode:
            return None
        return any(subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", sha, ref],
                                  capture_output=True).returncode == 0 for ref in refs)
    return check


def git_subject(repo):
    def subject(sha):
        r = subprocess.run(["git", "-C", repo, "log", "-1", "--format=%s", sha],
                           capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    return subject


def render_inventory(result, repo_slug, today):
    rows = []
    linked_prs = {n for i in result["issues"] for n in i["prs"]}
    for i in sorted(result["issues"], key=lambda i: i["number"]):
        if i["status"] in ("open", "uncertain"):
            prs = ", ".join(f"#{n}" for n in i["prs"]) or "—"
            title = (i.get("title") or "").replace("|", "\\|")
            rows.append(f"| #{i['number']} | {title} | {i['status'].capitalize()} | {prs} | "
                        f"[issue]({i['url']}) | {i['reason']} |")
    for it in result["items"]:
        if it["status"] in ("open", "uncertain") and not set(it["prs"]) & linked_prs:
            prs = ", ".join(f"#{n}" for n in it["prs"])
            title = it["title"].replace("|", "\\|")
            url = f"https://github.com/{repo_slug}/pull/{it['prs'][-1]}"
            why = ("pull request open or merged into an unmerged branch" if it["status"] == "open"
                   else "delivery cannot be verified")
            rows.append(f"| {it['id']} | {title} | {it['status'].capitalize()} | {prs} | "
                        f"[PR]({url}) | {why} |")
    head = ["# Open work inventory", "",
            f"One-time snapshot taken on {today} by the feature-retrospective bootstrap. It is not "
            "maintained: GitHub and Linear stay the source of truth for live statuses. Nothing "
            "listed here is described as delivered in the [retrospective](../RETROSPECTIVE_BACKLOG.md).",
            "", f"{len(rows)} items: open or uncertain issues, then pull requests not linked to "
            "any listed issue. A Linear id (ISM-<n>) is not the GitHub issue with the same number.",
            "", "| Ticket | Title | Status | Related PR | Evidence | Why not in the retrospective |",
            "|---|---|---|---|---|---|"]
    return "\n".join(head + rows) + "\n"


# --------------------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=".", help="repository root (default: .)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("upsert", help="create or update one entry")
    u.add_argument("--file", default=None)
    u.add_argument("--id", required=True)
    u.add_argument("--title")
    u.add_argument("--date", help="YYYY-MM-DD or 'unknown'; kept if the entry already has one")
    u.add_argument("--set-date", action="store_true", help="overwrite a recorded date")
    u.add_argument("--field", action="append", metavar="Field=value", help="set (empty value removes)")
    u.add_argument("--add", action="append", metavar="Field=a, b", help="append to a list field")
    l = sub.add_parser("lint", help="check the backlog")
    l.add_argument("--file", default=None)
    l.add_argument("--fix", action="store_true", help="rewrite in canonical order and format")
    sub.add_parser("check", help="substantive changes in the working tree?")
    f = sub.add_parser("fetch", help="download issues and PRs (network; bootstrap only)")
    f.add_argument("--github", default="IsmailMifdal/IADAF-YDAYS")
    f.add_argument("--out", required=True)
    f.add_argument("--confirm-bootstrap", action="store_true", required=True)
    c = sub.add_parser("classify", help="classify fetched issues and PRs")
    c.add_argument("--data", required=True)
    c.add_argument("--refs", default="origin/dev_v1,origin/main")
    i = sub.add_parser("inventory", help="write the open-work inventory (bootstrap only)")
    i.add_argument("--data", required=True)
    i.add_argument("--refs", default="origin/dev_v1,origin/main")
    i.add_argument("--github", default="IsmailMifdal/IADAF-YDAYS")
    i.add_argument("--out", required=True)
    i.add_argument("--date", default=dt.date.today().isoformat())
    i.add_argument("--confirm-bootstrap", action="store_true", required=True)
    sub.add_parser("session-start", help="hook")
    sub.add_parser("stop-hook", help="hook")
    a = ap.parse_args(argv)
    repo = a.repo

    if a.cmd in ("session-start", "stop-hook"):   # hooks never fail the session
        try:
            payload = read_hook_input()
            if a.cmd == "session-start":
                hook_session_start(repo, payload)
            else:
                out = hook_stop(repo, payload)
                if out:
                    print(json.dumps(out))
        except Exception as exc:  # noqa: BLE001 - fail open, but visibly
            print(json.dumps({"systemMessage": f"feature-retrospective {a.cmd} failed: {exc}. "
                              "The session continues without the retrospective reminder."}))
        return 0
    try:
        if a.cmd in ("upsert", "lint"):
            path = a.file or os.path.join(repo, BACKLOG)
            text = open(path).read() if os.path.exists(path) else "# Retrospective backlog\n"
            if a.cmd == "upsert":
                new, action = upsert(text, a.id, a.title, a.date, a.set_date,
                                     pairs(a.field), pairs(a.add))
                if action != "unchanged":
                    with open(path, "w") as fh:
                        fh.write(new)
                print(f"{a.id}: {action}")
                return 0
            if a.fix:
                header, entries = parse_backlog(text)
                with open(path, "w") as fh:
                    fh.write(render_backlog(header, entries))
                text = open(path).read()
            problems = lint(text)
            for p in problems:
                print(p)
            print(f"{len(parse_backlog(text)[1])} entries, {len(problems)} problem(s)")
            return 1 if problems else 0
        if a.cmd == "check":
            r = assess(repo)
            print(json.dumps(r, indent=1))
            return 0
        if a.cmd == "fetch":
            n_i, n_p = fetch(a.github, a.out)
            print(f"{n_i} issues and {n_p} pull requests written to {a.out}")
            return 0
        with open(os.path.join(a.data, "issues.json")) as fh:
            issues = json.load(fh)
        with open(os.path.join(a.data, "prs.json")) as fh:
            prs = json.load(fh)
        result = classify(issues, prs, git_reachable(repo, a.refs.split(",")), git_subject(repo))
        if a.cmd == "classify":
            print(json.dumps(result, indent=1))
            return 0
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        with open(a.out, "w") as fh:
            fh.write(render_inventory(result, a.github, a.date))
        print(f"inventory written to {a.out}")
        return 0
    except RetroError as err:
        print(f"error: {err}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
