#!/usr/bin/env python3
"""Git workflow guardian for IADAF: read-only checks of the local Git state.

Usage:
  guardian.py [check]                 full diagnosis of the current repository
  guardian.py branch-name NAME        validate a proposed branch name
  guardian.py pr --base B [--head H] [--title T] [--body B] [--github]
  guardian.py migration               report the gap between the current and target conventions
  guardian.py hook                    Claude Code PreToolUse hook (JSON on stdin)
  guardian.py session-start           Claude Code SessionStart hook (quiet when all is well)

Common options: --policy current|target, --config PATH, --repo PATH, --json.
Exit codes: 0 nothing above INFO, 1 at least one WARNING, 2 at least one BLOCKING,
3 usage or environment error. The hook modes always exit 0 and answer in JSON.

The script never changes Git state and never touches the network, except
`pr --github`, which reads the pull request through the GitHub CLI.
Python 3.8+ standard library only.
"""

import argparse
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

INFO, WARNING, BLOCKING = "INFO", "WARNING", "BLOCKING"
LEVEL_RANK = {INFO: 0, WARNING: 1, BLOCKING: 2}
DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "policy.json"


# ── Configuration ────────────────────────────────────────────────────────────

class ConfigError(Exception):
    pass


def load_policy(config_path=None, policy_name=None):
    path = Path(config_path) if config_path else DEFAULT_CONFIG
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"cannot read policy file {path}: {exc}")
    name = policy_name or os.environ.get("GIT_GUARDIAN_POLICY") or data.get("active_policy")
    policies = data.get("policies", {})
    if name not in policies:
        raise ConfigError(f"unknown policy '{name}' (available: {', '.join(policies)})")
    policy = dict(policies[name])
    policy["name"] = name
    policy["is_default"] = name == data.get("active_policy")
    policy["common"] = data.get("common", {})
    return policy


# ── Findings ─────────────────────────────────────────────────────────────────

class Finding:
    def __init__(self, level, code, message, rule="", fix="", command=""):
        self.level, self.code, self.message = level, code, message
        self.rule, self.fix, self.command = rule, fix, command

    def as_dict(self):
        return {k: v for k, v in vars(self).items() if v}


def worst(findings):
    rank = max((LEVEL_RANK[f.level] for f in findings), default=0)
    return rank


# ── Git helpers (read-only) ──────────────────────────────────────────────────

class Git:
    def __init__(self, repo):
        self.repo = str(repo)

    def run(self, *args):
        """Run git; return (exit code, stdout). Never raises on git failure."""
        try:
            proc = subprocess.run(
                ["git", "-C", self.repo, *args],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "LC_ALL": "C"},
            )
        except FileNotFoundError:
            raise ConfigError("git is not installed or not on PATH")
        return proc.returncode, proc.stdout.decode("utf-8", "replace")

    def out(self, *args):
        code, stdout = self.run(*args)
        return stdout.strip() if code == 0 else None

    def ref_exists(self, ref):
        return self.run("rev-parse", "--verify", "--quiet", ref + "^{commit}")[0] == 0

    def count(self, rng):
        value = self.out("rev-list", "--count", rng)
        return int(value) if value and value.isdigit() else None

    def merge_base(self, a, b):
        return self.out("merge-base", a, b)

    def is_ancestor(self, a, b):
        return self.run("merge-base", "--is-ancestor", a, b)[0] == 0

    def git_path(self, name):
        value = self.out("rev-parse", "--git-path", name)
        if not value:
            return None
        path = Path(value)
        return path if path.is_absolute() else Path(self.repo) / path


def find_repo(start):
    code, out = Git(start).run("rev-parse", "--show-toplevel")
    return out.strip() if code == 0 else None


# ── Branch naming ────────────────────────────────────────────────────────────

def role_names(policy):
    return policy["branches"]


def permanent_branches(policy):
    return set(policy["branches"].values()) | set(policy.get("protected", []))


def classify_branch(name, policy):
    """Return one of production, staging, integration, hotfix, work, deprecated, invalid."""
    for role, branch in policy["branches"].items():
        if name == branch:
            return role
    if name in policy.get("deprecated", []):
        return "deprecated"
    prefix = name.split("/", 1)[0] if "/" in name else ""
    if prefix in policy["hotfix_branches"]["prefixes"]:
        return "hotfix"
    if prefix in policy["work_branches"]["prefixes"]:
        return "work"
    return "invalid"


def _branch_regex(prefixes, ticket_mode, policy, with_ticket):
    max_words = policy["common"].get("slug_max_words", 5)
    slug = r"[a-z0-9]+(?:-[a-z0-9]+){0,%d}" % (max_words - 1)
    ticket = policy["ticket"]["branch_regex"] + "-"
    prefix = "(?:%s)" % "|".join(re.escape(p) for p in prefixes)
    if with_ticket:
        return re.compile(r"^%s/%s%s$" % (prefix, ticket, slug))
    if ticket_mode == "optional":
        return re.compile(r"^%s/(?:%s)?%s$" % (prefix, ticket, slug))
    return re.compile(r"^%s/%s$" % (prefix, slug))


def validate_branch_name(name, policy, published=False):
    """Return a list of findings for a branch name (empty when compliant)."""
    findings = []
    kind = classify_branch(name, policy)
    if kind in ("production", "staging", "integration"):
        return findings
    rule_ref = "CONTRIBUTING.md § 4" if policy["name"] == "current" else "target policy (MIGRATION.md)"
    if kind == "deprecated":
        findings.append(Finding(
            WARNING, "GWG033",
            f"'{name}' belongs to the previous convention; the '{policy['name']}' policy uses "
            f"'{policy['branches']['integration']}' for integration.",
            rule=rule_ref, fix="Run `guardian.py migration` and follow MIGRATION.md once approved."))
        return findings
    group = policy["hotfix_branches"] if kind == "hotfix" else policy["work_branches"]
    prefixes = group["prefixes"] if kind != "invalid" else (
        policy["work_branches"]["prefixes"] + policy["hotfix_branches"]["prefixes"])
    mode = group.get("ticket_in_name", "required")
    strict = _branch_regex(prefixes, mode, policy, with_ticket=(mode == "required"))
    if strict.match(name):
        return findings
    loose = _branch_regex(prefixes, "forbidden", policy, with_ticket=False)
    suggestion = suggest_branch_name(name, policy, kind)
    published_note = (" The branch is already published: renaming it means pushing a new "
                      "branch and deleting the old one, which needs your approval and must "
                      "be coordinated with anyone who checked it out.") if published else ""
    if mode == "required" and loose.match(name):
        findings.append(Finding(
            WARNING, "GWG032", f"Branch '{name}' has no task reference (expected "
            f"'{policy['ticket']['branch_token'].format(n='<n>')}' after the prefix).",
            rule=rule_ref, fix="Add the Linear task number." + published_note,
            command=_rename_command(name, suggestion, published)))
    else:
        findings.append(Finding(
            WARNING, "GWG030", f"Branch name '{name}' does not follow the '{policy['name']}' "
            f"convention ({describe_branch_format(policy)}).",
            rule=rule_ref, fix=f"Suggested name: {suggestion}." + published_note,
            command=_rename_command(name, suggestion, published)))
    return findings


def _rename_command(old, new, published):
    old_q = shlex.quote(old)
    new_q = new if "<" in new else shlex.quote(new)
    note = "   # replace <n> with the Linear task number" if "<" in new else ""
    if published:
        return (f"git branch -m {old_q} {new_q} && git push -u origin {new_q}   "
                f"# then, after approval: git push origin --delete {old_q}" + note.replace("   #", ";"))
    return f"git branch -m {old_q} {new_q}" + note


def describe_branch_format(policy):
    work = policy["work_branches"]
    token = policy["ticket"]["branch_token"].format(n="<n>")
    ticket = {"required": f"{token}-", "optional": f"[{token}-]"}.get(work["ticket_in_name"], "")
    return f"<{'|'.join(work['prefixes'])}>/{ticket}<short-slug>"


KEYWORD_PREFIX = {
    "fix": "fix", "bug": "fix", "bugfix": "fix", "hotfix": "hotfix", "doc": "docs",
    "docs": "docs", "audit": "docs", "readme": "docs", "test": "test", "tests": "test",
    "refactor": "refactor", "chore": "chore", "ci": "ci", "build": "build", "perf": "perf",
    "feat": "feat", "feature": "feat",
}


TYPE_WORDS = {"feat", "feature", "fix", "bugfix", "hotfix", "docs", "chore", "refactor", "ci", "build",
              "perf", "test", "tests"}


def suggest_branch_name(name, policy, kind=None):
    work = policy["work_branches"]
    words = [w for w in re.split(r"[^a-z0-9]+", name.lower()) if w]
    prefix = None
    if words and words[0] in KEYWORD_PREFIX:
        prefix = KEYWORD_PREFIX[words[0]]
        words = words[1:]
    if prefix is None:
        keyword = next((w for w in words if w in KEYWORD_PREFIX), None)
        if keyword:
            prefix = KEYWORD_PREFIX[keyword]
            if keyword in TYPE_WORDS:  # a type word, not a description: drop it
                words = [w for w in words if w != keyword]
    # Map between the two vocabularies (feat <-> feature).
    allowed = work["prefixes"] + policy["hotfix_branches"]["prefixes"]
    if prefix == "feat" and "feat" not in allowed and "feature" in allowed:
        prefix = "feature"
    if prefix not in allowed:
        prefix = work["default_prefix"]
    # A bare leading number is often an issue number, not a Linear id: drop it.
    words = [w for w in words if not w.isdigit()] or ["change"]
    words = [w for w in words if w not in ("ism",)][: policy["common"].get("slug_max_words", 5)]
    group = policy["hotfix_branches"] if prefix in policy["hotfix_branches"]["prefixes"] else work
    ticket = ""
    match = re.search(r"ism-?(\d+)", name.lower())
    if match:
        ticket = policy["ticket"]["branch_token"].format(n=match.group(1)) + "-"
        words = [w for w in words if w != match.group(1)] or ["change"]
    elif group.get("ticket_in_name") == "required":
        ticket = policy["ticket"]["branch_token"].format(n="<n>") + "-"
    return f"{prefix}/{ticket}{'-'.join(words)}"


# ── Repository state ─────────────────────────────────────────────────────────

def status_entries(git):
    """Parse `git status --porcelain -z`: return (staged, unstaged, untracked) path lists."""
    code, out = git.run("status", "--porcelain=v1", "-z", "--untracked-files=all")
    if code != 0:
        return [], [], []
    staged, unstaged, untracked = [], [], []
    parts = out.split("\0")
    i = 0
    while i < len(parts):
        entry = parts[i]
        i += 1
        if len(entry) < 4:
            continue
        x, y, path = entry[0], entry[1], entry[3:]
        if x in "RC":
            i += 1  # the original path follows a rename or copy
        if x == "?" and y == "?":
            untracked.append(path)
            continue
        if x not in " ?!":
            staged.append(path)
        if y not in " ?!":
            unstaged.append(path)
    return staged, unstaged, untracked


def is_sensitive(path, policy):
    common = policy["common"]
    base = path.replace("\\", "/").rsplit("/", 1)[-1]
    norm = path.replace("\\", "/")
    for pattern in common.get("sensitive_exceptions", []):
        if fnmatch.fnmatch(base, pattern) or fnmatch.fnmatch(norm, pattern):
            return False
    return any(fnmatch.fnmatch(base, p) or fnmatch.fnmatch(norm, p)
               for p in common.get("sensitive_patterns", []))


def operation_in_progress(git):
    markers = [("MERGE_HEAD", "merge"), ("rebase-merge", "rebase"), ("rebase-apply", "rebase or am"),
               ("CHERRY_PICK_HEAD", "cherry-pick"), ("REVERT_HEAD", "revert"), ("BISECT_LOG", "bisect")]
    for name, label in markers:
        path = git.git_path(name)
        if path is not None and path.exists():
            return label
    return None


def resolve_branch_ref(git, branch, remote):
    """Prefer the remote-tracking ref (shared truth), fall back to the local branch."""
    for ref in (f"refs/remotes/{remote}/{branch}", f"refs/heads/{branch}"):
        if git.ref_exists(ref):
            return ref
    return None


def short(ref):
    return ref.replace("refs/remotes/", "").replace("refs/heads/", "") if ref else ref


def upstream_of(git, branch):
    return git.out("rev-parse", "--abbrev-ref", "--symbolic-full-name", f"{branch}@{{upstream}}")


def is_published(git, branch, remote):
    """Pushed under its own name. A branch created from origin/dev_v1 tracks dev_v1 but is not published."""
    upstream = upstream_of(git, branch) or ""
    return upstream.split("/", 1)[-1] == branch or git.ref_exists(f"refs/remotes/{remote}/{branch}")


def current_branch(git):
    name = git.out("symbolic-ref", "--quiet", "--short", "HEAD")
    return name or None


def analyse_ancestry(git, policy, expected_role):
    """Compare HEAD with every permanent branch to tell where it forked from.

    Returns (status, details, finding|None) where status is verified, likely or unknown.
    """
    remote = policy["common"].get("remote", "origin")
    expected_branch = policy["branches"].get(expected_role)
    candidates = {}
    for role, branch in policy["branches"].items():
        ref = resolve_branch_ref(git, branch, remote)
        if not ref:
            continue
        base = git.merge_base("HEAD", ref)
        if not base:
            continue
        candidates[role] = {"ref": ref, "base": base, "ahead": git.count(f"{base}..HEAD"),
                            "behind": git.count(f"HEAD..{ref}")}
    shallow = git.out("rev-parse", "--is-shallow-repository") == "true"
    if expected_role not in candidates:
        if not candidates:
            reason = ("the clone is shallow" if shallow else
                      "no permanent branch shares history with HEAD (unrelated histories, "
                      "or the permanent branches are not fetched)")
            return "unknown", {}, Finding(
                WARNING, "GWG054", f"Cannot establish where this branch starts: {reason}.",
                rule="Work branches start from an up-to-date " + str(expected_branch),
                fix="Fetch the permanent branches (network) and re-run the check"
                    + (", or deepen the clone" if shallow else "") + ".",
                command=f"git fetch {remote} {expected_branch}" + (" --deepen=200" if shallow else ""))
        return "unknown", {}, None  # missing expected branch is reported elsewhere
    exp = candidates[expected_role]
    closest_role = min(candidates, key=lambda r: (candidates[r]["ahead"], r != expected_role))
    closest = candidates[closest_role]
    details = {"expected": short(exp["ref"]), "fork_point": exp["base"][:10],
               "ahead": exp["ahead"], "behind": exp["behind"]}
    if closest_role != expected_role and closest["ahead"] < exp["ahead"] \
            and not git.is_ancestor(closest["base"], exp["ref"]):
        details["likely_base"] = short(closest["ref"])
        return "likely", details, Finding(
            WARNING, "GWG053",
            f"This branch probably started from {short(closest['ref'])}, not from "
            f"{short(exp['ref'])}: {exp['ahead']} commits since the fork point with "
            f"{short(exp['ref'])}, only {closest['ahead']} with {short(closest['ref'])}.",
            rule=f"{expected_role} branches start from {expected_branch}",
            fix=(f"If unintended, move only your own commits onto {expected_branch} "
                 f"(rebase --onto). This rewrites the branch: ask first, and never do it on a "
                 f"published branch that others use."),
            command=f"git rebase --onto {short(exp['ref'])} {short(closest['ref'])}   # needs approval")
    return "verified", details, None


# ── Main check ───────────────────────────────────────────────────────────────

def run_check(repo, policy):
    git = Git(repo)
    findings = []
    remote = policy["common"].get("remote", "origin")
    state = {"policy": policy["name"], "policy_description": policy["description"],
             "repository": Path(repo).name}

    if git.out("rev-parse", "--is-shallow-repository") == "true":
        findings.append(Finding(INFO, "GWG055", "Shallow clone: ancestry checks may be incomplete.",
                                fix="Deepen the clone if a check reports unknown ancestry.",
                                command="git fetch --deepen=200"))
    remotes = (git.out("remote") or "").split()
    if remote not in remotes:
        findings.append(Finding(INFO, "GWG057", f"No '{remote}' remote: checks use local branches only."))
    else:
        fetch_head = git.git_path("FETCH_HEAD")
        days = policy["common"].get("stale_fetch_days", 7)
        if fetch_head is None or not fetch_head.exists():
            findings.append(Finding(INFO, "GWG056", "Remote-tracking branches were never fetched in this clone.",
                                    fix="Fetching contacts the remote; run it when you want fresh results.",
                                    command=f"git fetch {remote}"))
        else:
            age = (time.time() - fetch_head.stat().st_mtime) / 86400
            if age > days:
                findings.append(Finding(INFO, "GWG056", f"Last fetch was {age:.0f} days ago: "
                                        f"remote branches may be out of date.",
                                        fix="Fetching contacts the remote; run it before relying on "
                                            "ahead/behind counts.", command=f"git fetch {remote}"))

    op = operation_in_progress(git)
    if op:
        state["operation_in_progress"] = op
        verb = op.split()[0]
        how = ("end it with `git bisect reset`" if verb == "bisect" else
               f"finish it (`git {verb} --continue`) or, after checking, abort it (`git {verb} --abort`)")
        findings.append(Finding(WARNING, "GWG010", f"A {op} is in progress.",
                                rule="Finish or abort an operation before starting another",
                                fix=f"Resolve it first: {how}. This needs your decision."))

    staged, unstaged, untracked = status_entries(git)
    state["working_tree"] = {"staged": len(staged), "modified": len(unstaged), "untracked": len(untracked)}
    dirty = bool(staged or unstaged)
    for path in staged:
        if is_sensitive(path, policy):
            findings.append(Finding(BLOCKING, "GWG040", f"Sensitive file staged: {path}.",
                                    rule="No secret in the repository (CONTRIBUTING.md § 8)",
                                    fix="Unstage it (the file stays on disk) and check .gitignore.",
                                    command=f"git restore --staged -- {shlex.quote(path)}"))
    ignored_sensitive = [p for p in untracked if is_sensitive(p, policy)]
    for path in ignored_sensitive:
        findings.append(Finding(WARNING, "GWG041", f"Sensitive file not ignored by Git: {path}.",
                                rule="Secrets live in untracked, ignored files",
                                fix="Add it to .gitignore so that it can never be staged by mistake."))
    if dirty or untracked:
        findings.append(Finding(INFO, "GWG042",
                                f"Uncommitted work: {len(staged)} staged, {len(unstaged)} modified, "
                                f"{len(untracked)} untracked. Preserve it before switching branches.",
                                fix="Commit it on the right branch, or carry it with `git switch -c <new>` "
                                    "(keeps changes). Stash only with your approval."))

    branch = current_branch(git)
    state["branch"] = branch
    if not branch:
        head = git.out("rev-parse", "--short", "HEAD")
        state["detached_at"] = head
        findings.append(Finding(WARNING, "GWG011", f"Detached HEAD at {head or 'an unborn commit'}: "
                                f"new commits would belong to no branch.",
                                rule="Work happens on a named work branch",
                                fix="Create a branch here to keep any work (non-destructive).",
                                command="git switch -c " + suggest_branch_name("change", policy)))
        return state, findings

    upstream = upstream_of(git, branch)
    state["upstream"] = upstream
    kind = classify_branch(branch, policy)
    state["branch_kind"] = kind
    published = is_published(git, branch, remote)

    if kind in ("production", "staging", "integration"):
        ahead_of_remote = None
        remote_ref = resolve_branch_ref(git, branch, remote)
        if remote_ref and remote_ref.startswith("refs/remotes/"):
            ahead_of_remote = git.count(f"{remote_ref}..HEAD")
            behind = git.count(f"HEAD..{remote_ref}")
            if behind:
                findings.append(Finding(WARNING, "GWG051", f"Local {branch} is {behind} commit(s) behind "
                                        f"{short(remote_ref)}.", rule="Start from an up-to-date base",
                                        fix="Fast-forward it (no merge commit, fails safely if diverged).",
                                        command=f"git pull --ff-only {remote} {branch}"))
        suggestion = suggest_branch_name("change", policy)
        if dirty or ahead_of_remote:
            what = (f"{len(staged) + len(unstaged)} changed file(s)" if dirty else "") + \
                   (" and " if dirty and ahead_of_remote else "") + \
                   (f"{ahead_of_remote} local commit(s) not on {remote}" if ahead_of_remote else "")
            findings.append(Finding(BLOCKING, "GWG020", f"You have {what} on protected branch '{branch}' "
                                    f"({kind}).",
                                    rule=f"No direct work on {branch}: changes reach it through a reviewed PR",
                                    fix="Move the work to a work branch; `git switch -c` keeps uncommitted "
                                        "changes. Local commits on the protected branch then need to be "
                                        "removed from it, which is destructive: ask first.",
                                    command=f"git switch -c {suggestion}"))
        else:
            level = WARNING if kind == "production" else INFO
            findings.append(Finding(level, "GWG021", f"You are on protected branch '{branch}' ({kind}). "
                                    f"Create a work branch before changing anything.",
                                    rule=f"Work branches start from {policy['branches']['integration']}",
                                    command=(f"git switch {policy['branches']['integration']} && git pull --ff-only "
                                             f"&& git switch -c {suggestion}") if kind == "production"
                                    else f"git switch -c {suggestion}"))
        findings.extend(migration_findings(git, policy))
        return state, findings

    findings.extend(validate_branch_name(branch, policy, published=published))
    expected_role = policy["hotfix_branches"]["base"] if kind == "hotfix" else policy["work_branches"]["base"]
    expected_branch = policy["branches"][expected_role]
    if not resolve_branch_ref(git, expected_branch, remote):
        findings.append(Finding(WARNING, "GWG050",
                                f"The {expected_role} branch '{expected_branch}' is not available locally "
                                f"(neither {remote}/{expected_branch} nor {expected_branch}).",
                                rule=f"Work branches start from {expected_branch}",
                                fix="Fetch it (network) if it exists on the remote; if it does not, the "
                                    "active policy does not match the repository: see `guardian.py migration`.",
                                command=f"git fetch {remote} {expected_branch}"))
    else:
        local_ref = f"refs/heads/{expected_branch}"
        remote_ref = f"refs/remotes/{remote}/{expected_branch}"
        if git.ref_exists(local_ref) and git.ref_exists(remote_ref):
            behind = git.count(f"{local_ref}..{remote_ref}")
            if behind:
                findings.append(Finding(WARNING, "GWG051", f"Local {expected_branch} is {behind} commit(s) "
                                        f"behind {remote}/{expected_branch}: a branch created from it now "
                                        f"would start from an outdated base.",
                                        rule="Start from an up-to-date base",
                                        command=f"git switch {expected_branch} && git pull --ff-only"))
    status, details, finding = analyse_ancestry(git, policy, expected_role)
    state["ancestry"] = dict(details, status=status)
    if finding:
        findings.append(finding)
    if status != "unknown" and details.get("behind"):
        threshold = policy["common"].get("behind_warning_threshold", 20)
        level = WARNING if details["behind"] > threshold else INFO
        findings.append(Finding(level, "GWG052", f"Branch is {details['behind']} commit(s) behind "
                                f"{details['expected']}.",
                                rule=f"Keep work branches close to {expected_branch} (threshold {threshold})",
                                fix="Update it before opening or merging the PR. Merging keeps history; "
                                    "rebasing a published branch needs approval.",
                                command=f"git merge {details['expected']}"))
    findings.extend(migration_findings(git, policy))
    return state, findings


# ── Migration (current -> target) ────────────────────────────────────────────

def migration_findings(git, policy):
    remote = policy["common"].get("remote", "origin")
    present = {b: bool(resolve_branch_ref(git, b, remote))
               for b in set(policy["branches"].values()) | set(policy.get("deprecated", []))}
    findings = []
    missing = [b for b in policy["branches"].values() if not present.get(b)]
    legacy = [b for b in policy.get("deprecated", []) if present.get(b)]
    if policy["name"] != "current" and (missing or legacy):
        findings.append(Finding(
            WARNING, "GWG060",
            f"The repository does not match the '{policy['name']}' policy yet: "
            + ", ".join(filter(None, [
                f"missing {', '.join(missing)}" if missing else "",
                f"legacy branches still present: {', '.join(legacy)}" if legacy else ""])) + ".",
            rule="The target convention is a proposal until the team approves the migration",
            fix="Use the current policy, or apply MIGRATION.md once approved (nothing is done automatically)."))
    return findings


def migration_report(git, policy_current, policy_target):
    remote = policy_current["common"].get("remote", "origin")
    names = sorted(set(policy_current["branches"].values()) | set(policy_target["branches"].values()))
    rows = {}
    for b in names:
        ref = resolve_branch_ref(git, b, remote)
        rows[b] = {"ref": short(ref) if ref else None,
                   "commit": (git.out("rev-parse", "--short", ref) if ref else None)}
    pairs = [("dev_v1", "develop"), ("develop", "main"), ("dev_v1", "main")]
    divergence = []
    for a, b in pairs:
        ra, rb = rows.get(a, {}).get("ref"), rows.get(b, {}).get("ref")
        if ra and rb:
            divergence.append({"from": a, "to": b,
                               "only_in_" + a: git.count(f"{rb}..{ra}"),
                               "only_in_" + b: git.count(f"{ra}..{rb}")})
    return {"branches": rows, "divergence": divergence,
            "target_ready": bool(rows.get(policy_target["branches"]["integration"], {}).get("ref"))}


# ── Pull requests ────────────────────────────────────────────────────────────

def check_pr(repo, policy, base, head, title=None, body=None, github=None):
    git = Git(repo)
    findings = []
    remote = policy["common"].get("remote", "origin")
    head_role, base_role = classify_branch(head, policy), classify_branch(base, policy)
    production = policy["branches"]["production"]
    flows = policy["pr"]["flows"]
    src = "work" if head_role in ("work", "invalid") else head_role
    flow = next((f for f in flows if f["from"] == src and policy["branches"].get(f["to"]) == base), None)
    if head_role == "invalid":
        findings.extend(validate_branch_name(head, policy, published=True))
    if flow is None:
        allowed = [policy["branches"][f["to"]] for f in flows if f["from"] == src]
        level = BLOCKING if base == production or base_role in ("staging",) else WARNING
        findings.append(Finding(
            level, "GWG070", f"A PR from '{head}' ({head_role}) to '{base}' is not an approved path.",
            rule="Approved paths: " + "; ".join(
                f"{f['from']} -> {policy['branches'][f['to']]}" for f in flows),
            fix=(f"Target {', '.join(allowed)} instead." if allowed else
                 "Start a work branch from " + policy["branches"]["integration"] + ".")
            + (" Releases follow " + " -> ".join(policy["branches"][r] for r in policy["release_path"]) + "."
               if base == production else "")))
    else:
        if flow.get("release") or base == production:
            findings.append(Finding(INFO, "GWG074",
                                    f"Release PR '{head}' -> '{base}': needs the approval of "
                                    f"{policy['release_approver']} and green checks; merged with a "
                                    f"{flow.get('merge', 'merge commit')}, never by an assistant.",
                                    rule="Only the project lead merges into production"))
    if src in ("work", "hotfix") and title is not None:
        if not re.match(policy["pr"]["title_regex"], title):
            findings.append(Finding(WARNING, "GWG071", f"PR title does not follow "
                                    f"'<type>(<scope>): <subject>': {title!r}.",
                                    rule="CONTRIBUTING.md § 4 and § 6"))
        if policy["pr"].get("ticket_in_title") == "required" and \
                not re.search(policy["ticket"]["title_regex"], title):
            findings.append(Finding(WARNING, "GWG072", "PR title must end with the task reference, "
                                    "e.g. '(ISM-123)'.", rule="CONTRIBUTING.md § 6"))
    if src in ("work", "hotfix") and body is not None and \
            not re.search(policy["ticket"]["body_regex"], body):
        findings.append(Finding(WARNING, "GWG072", "PR description should end with 'Fixes ISM-<n>'.",
                                rule="CONTRIBUTING.md § 6"))
    head_ref = resolve_branch_ref(git, head, remote)
    base_ref = resolve_branch_ref(git, base, remote)
    if head_ref and base_ref:
        behind = git.count(f"{head_ref}..{base_ref}")
        if behind:
            findings.append(Finding(WARNING if behind > policy["common"].get("behind_warning_threshold", 20)
                                    else INFO, "GWG073",
                                    f"'{head}' is {behind} commit(s) behind '{base}' (local refs).",
                                    fix="Update the branch before merge; CI runs on the merge result."))
    elif not base_ref:
        findings.append(Finding(INFO, "GWG076", f"'{base}' is not available locally: behind count skipped."))
    if github:
        findings.extend(github_pr_findings(github))
    return findings


def github_pr_findings(data):
    """Interpret `gh pr view --json ...` output. Reports facts only, never protections."""
    findings = []
    decision = data.get("reviewDecision") or "NONE"
    if decision != "APPROVED":
        findings.append(Finding(WARNING, "GWG075", f"Review decision on GitHub: {decision}.",
                                rule="Two approvals: a teammate, then the project lead (CONTRIBUTING.md § 7)"))
    failing = [c.get("name") or c.get("context") for c in data.get("statusCheckRollup") or []
               if (c.get("conclusion") or c.get("state") or "").upper() in
               ("FAILURE", "ERROR", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED")]
    if failing:
        findings.append(Finding(WARNING, "GWG075", "Failing checks: " + ", ".join(sorted(set(failing))) + "."))
    if (data.get("mergeStateStatus") or "").upper() == "BEHIND":
        findings.append(Finding(WARNING, "GWG073", "GitHub reports the PR as behind its base branch."))
    findings.append(Finding(INFO, "GWG077", "Branch protections are not read by this check: only an "
                            "administrator can verify them (see README, 'What GitHub must enforce')."))
    return findings


def fetch_github_pr(repo, number):
    fields = "baseRefName,headRefName,title,body,reviewDecision,mergeStateStatus,statusCheckRollup,isDraft"
    try:
        proc = subprocess.run(["gh", "pr", "view", str(number), "--json", fields], cwd=repo,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError:
        raise ConfigError("the GitHub CLI (gh) is not installed")
    if proc.returncode != 0:
        raise ConfigError("gh pr view failed: " + proc.stderr.decode("utf-8", "replace").strip())
    return json.loads(proc.stdout.decode("utf-8"))


# ── Claude Code hook ─────────────────────────────────────────────────────────

SEPARATORS = {"&&", "||", ";", "|", "&", "(", ")", "|&", ";;"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
# Wrappers run the command that follows them; the set holds the options that take a value.
WRAPPERS = {"sudo": {"-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U"}, "command": set(),
            "env": {"-u", "-C", "--chdir", "--unset"}, "time": {"-o", "-f"}, "nohup": set(),
            "exec": {"-a"}, "nice": {"-n"}, "timeout": {"-s", "-k", "--signal", "--kill-after"},
            "xargs": {"-I", "-n", "-L", "-P", "-d", "-E", "-s", "-a"}, "stdbuf": {"-i", "-o", "-e"}}
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
QUICK_FILTER = re.compile(r"(?<![\w.-])(git|gh|eval)(?![\w-])|\.exe\b")
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][\w.-]*)\1")


def strip_heredocs(command):
    """Remove here-document bodies, which are data, not commands.

    Returns (command without bodies, bodies of unquoted here-documents). An unquoted
    body still expands $(...) and backticks, so the caller analyses those.
    """
    lines, out, live_bodies = command.split("\n"), [], []
    i = 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        for m in HEREDOC.finditer(line):
            if _in_single_quotes(line, m.start()):
                continue
            quoted, tag, dash = bool(m.group(1)), m.group(2), m.group(0).startswith("<<-")
            body = []
            while i < len(lines):
                end = lines[i].lstrip("\t") if dash else lines[i]
                i += 1
                if end == tag:
                    break
                body.append(lines[i - 1])
            if not quoted:
                live_bodies.append("\n".join(body))
    return "\n".join(out), live_bodies


def _in_single_quotes(line, pos):
    """True if position pos of the line is inside a single-quoted string."""
    inside, i = False, 0
    while i < pos:
        if line[i] == "\\" and not inside:
            i += 2
            continue
        if line[i] == "'":
            inside = not inside
        i += 1
    return inside


def substitutions(text):
    """Commands run by $(...) and backticks, also inside double quotes."""
    found, i, quote = [], 0, None
    while i < len(text):
        ch = text[i]
        if ch == "\\" and quote != "'":
            i += 2
            continue
        if quote == "'":
            if ch == "'":
                quote = None
        elif ch == "'" and quote is None:
            quote = "'"
        elif ch == '"':
            quote = None if quote == '"' else '"'
        elif text.startswith("$(", i) and not text.startswith("$((", i):
            depth, j = 1, i + 2
            while j < len(text) and depth:
                if text[j] == "(":
                    depth += 1
                elif text[j] == ")":
                    depth -= 1
                j += 1
            found.append(text[i + 2:j - 1])
            i = j
            continue
        elif ch == "`":
            j = text.find("`", i + 1)
            if j == -1:
                break
            found.append(text[i + 1:j])
            i = j + 1
            continue
        i += 1
    return found


def _unquoted_newlines_to_semicolons(command):
    out, quote, depth, i = [], None, 0, 0
    while i < len(command):
        ch = command[i]
        if ch == "\\" and quote != "'":
            out.append(command[i:i + 2])
            i += 2
            continue
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif command.startswith("$(", i):
            depth += 1
        elif ch == ")" and depth:
            depth -= 1
        elif ch == "\n" and depth == 0:
            ch = ";"
        out.append(ch)
        i += 1
    return "".join(out)


def split_commands(command, complete=None):
    """Split a shell command line into simple commands (lists of words).

    This is a subset of shell parsing: lists, pipes, subshells, redirections and
    quoting. If `complete` is a list, False is appended when the line could not be
    tokenised (unbalanced quotes), in which case a rough split is used.
    """
    text = _unquoted_newlines_to_semicolons(command)
    try:
        lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        lexer.commenters = ""
        tokens = list(lexer)
    except ValueError:
        if complete is not None:
            complete.append(False)
        tokens = text.replace(";", " ; ").replace("&&", " && ").replace("|", " | ").split()
    commands, current = [], []
    skip_target = False
    for tok in tokens:
        if skip_target:  # the file or descriptor of a redirection: not an argument
            skip_target = False
            continue
        if tok and set(tok) <= set("<>&") and ("<" in tok or ">" in tok):
            if current and current[-1].isdigit():  # "2" in "2>&1"
                current.pop()
            skip_target = True
            continue
        if tok in SEPARATORS or set(tok) <= set(";&|()") and tok:
            if current:
                commands.append(current)
            current = []
        else:
            current.append(tok)
    if current:
        commands.append(current)
    return commands


def strip_wrappers(words, cwd=None):
    """Drop environment assignments and wrappers (sudo, env, timeout…).

    Returns (words, cwd): `env -C DIR` changes the directory of the command."""
    i = 0
    while i < len(words):
        w = words[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w):
            i += 1
            continue
        name = os.path.basename(w)
        if name not in WRAPPERS:
            break
        with_value = WRAPPERS[name]
        i += 1
        while i < len(words) and words[i].startswith("-") and words[i] != "--":
            opt = words[i]
            if opt in with_value and i + 1 < len(words):
                if name == "env" and opt in ("-C", "--chdir") and cwd is not None:
                    cwd = os.path.join(cwd, os.path.expanduser(words[i + 1]))
                i += 2
            else:
                if name == "env" and opt.startswith("--chdir=") and cwd is not None:
                    cwd = os.path.join(cwd, os.path.expanduser(opt.split("=", 1)[1]))
                i += 1
        if i < len(words) and words[i] == "--":
            i += 1
        if name == "timeout" and i < len(words):
            i += 1  # the duration
        while name == "env" and i < len(words) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[i]):
            i += 1
    return words[i:], cwd


def parse_git(words, cwd):
    """Return (repo path, subcommand, args) for a git invocation."""
    i, repo = 1, cwd
    while i < len(words) and words[i].startswith("-"):
        opt = words[i]
        if opt in GIT_OPTS_WITH_VALUE:
            if opt == "-C" and i + 1 < len(words):
                repo = os.path.join(repo, words[i + 1])
            i += 2
        else:
            i += 1
    if i >= len(words):
        return repo, None, []
    return repo, words[i], words[i + 1:]


class Decision:
    def __init__(self):
        self.level, self.reasons, self.warnings = None, [], []

    def deny(self, code, text):
        self.level = "deny"
        self.reasons.append(f"[BLOCKING {code}] {text}")

    def ask(self, code, text):
        if self.level != "deny":
            self.level = "ask"
        self.reasons.append(f"[APPROVAL {code}] {text}")

    def warn(self, code, text):
        self.warnings.append(f"[WARNING {code}] {text}")


def _override():
    return os.environ.get("GIT_GUARDIAN_ALLOW_PROTECTED") == "1"


def _flags(args):
    flags = set()
    for a in args:
        if a.startswith("--"):
            flags.add(a.split("=", 1)[0])
        elif a.startswith("-") and len(a) > 1:
            flags.update("-" + c for c in a[1:])
    return flags


def _positional(args, with_value=()):
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if a == "--":
            continue
        if a in with_value:
            skip = True
            continue
        if not a.startswith("-"):
            out.append(a)
    return out


def hook_git(decision, policy, repo, sub, args):
    git = Git(repo)
    if find_repo(repo) is None:
        return
    protected = set(policy.get("protected", [])) | set(policy["branches"].values())
    production = policy["branches"]["production"]
    branch = current_branch(git)
    flags = _flags(args)
    remote = policy["common"].get("remote", "origin")
    stop = "Run it yourself in a terminal only if you are sure; the guardian never does it for you."

    def protected_change(code, verb):
        text = (f"{verb} on protected branch '{branch}'. Changes reach it only through a reviewed PR. "
                f"Create a work branch instead: git switch -c {suggest_branch_name('change', policy)}")
        if _override() and branch != production:
            decision.ask(code, text + " (GIT_GUARDIAN_ALLOW_PROTECTED=1 set: confirm the exception.)")
        else:
            decision.deny(code, text)

    if sub == "add":
        if "--dry-run" in flags or "-n" in flags:
            return
        if {"-A", "--all", "--no-ignore-removal"} & flags or \
                any(a in (".", "./", ":/", ":(top)", "*", "-") or a.endswith("/.") for a in _positional(args)):
            decision.deny("GWG081", "`git add .`, `git add -A` and wildcards are forbidden (AGENTS.md): "
                          "stage explicit paths, e.g. `git add path/to/file`.")
        return

    if sub in ("commit", "cherry-pick", "revert", "am"):
        if args[:1] and args[0] in ("--continue", "--abort", "--skip", "--quit"):
            return
        if "--dry-run" in flags:
            return
        if branch in protected:
            protected_change("GWG082", f"`git {sub}`")
        elif branch is None:
            decision.warn("GWG011", "Detached HEAD: this commit would belong to no branch.")
        else:
            for f in validate_branch_name(branch, policy, published=is_published(git, branch, remote)):
                decision.warn(f.code, f.message + " " + f.fix)
        if sub == "commit":
            staged, _, _ = status_entries(git)
            secrets = [p for p in staged if is_sensitive(p, policy)]
            if secrets:
                decision.deny("GWG083", "Sensitive file(s) staged: " + ", ".join(secrets)
                              + ". Unstage with `git restore --staged -- <file>`.")
        return

    if sub == "push":
        if "--dry-run" in flags or "-n" in flags:
            return
        positional = _positional(args, with_value=("--repo", "-o", "--push-option", "--receive-pack",
                                                   "--exec"))
        refspecs = positional[1:]
        force = bool({"-f", "--force", "--force-with-lease", "--force-if-includes"} & flags) or \
            any(r.startswith("+") for r in refspecs)
        if {"--all", "--mirror", "--branches"} & flags:
            decision.deny("GWG085", "`git push --all/--mirror` would push protected branches. Push your "
                          "work branch only.")
            return
        targets, deletions, tags = [], [], []
        if "--tags" in flags or "--follow-tags" in flags:
            tags.append("--tags")
        if not refspecs:
            if branch:
                targets.append(branch)
        for spec in refspecs:
            spec = spec.lstrip("+")
            src, sep, dst = spec.partition(":")
            if not sep:
                dst = src
            if sep and not src:
                deletions.append(dst)
                continue
            if dst in ("HEAD", "@"):
                dst = branch or dst
            if dst.startswith("refs/tags/") or re.match(r"^v\d", dst):
                tags.append(dst)
                continue
            targets.append(dst.replace("refs/heads/", ""))
        if {"-d", "--delete"} & flags:
            deletions.extend(targets)
            targets = []
        for name in deletions:
            if name in protected:
                decision.deny("GWG086", f"Deleting protected branch '{name}' is never allowed.")
            else:
                decision.ask("GWG086", f"Deletes remote branch '{name}'. Check that its PR is merged "
                             f"and nobody else uses it.")
        for name in targets:
            if name in protected:
                text = f"Direct push to protected branch '{name}'. Push a work branch and open a PR."
                if _override() and name != production and not force:
                    decision.ask("GWG084", text + " (exception requested via GIT_GUARDIAN_ALLOW_PROTECTED=1)")
                else:
                    decision.deny("GWG084", text)
            elif force:
                decision.ask("GWG087", f"Force push to '{name}' rewrites published history. Prefer "
                             f"--force-with-lease, and only on your own branch.")
            else:
                for f in validate_branch_name(name, policy, published=True):
                    decision.warn(f.code, f.message + " " + f.fix)
        for tag in tags:
            decision.ask("GWG088", f"Pushes release tag(s) {tag}: publishing a version triggers the "
                         f"release workflow and is the project lead's decision.")
        return

    if sub == "reset" and ({"--hard", "--merge", "--keep"} & flags):
        decision.ask("GWG090", "`git reset --hard` discards uncommitted work for good. " + stop)
    elif sub == "clean" and ({"-f", "--force"} & flags) and not ({"-n", "--dry-run"} & flags):
        decision.ask("GWG091", "`git clean -f` deletes untracked files for good (they are not in Git). " + stop)
    elif sub == "checkout":
        pos = _positional(args, with_value=("-b", "-B", "--orphan"))
        if {"-f", "--force"} & flags or "--" in args or "." in pos or "-B" in args:
            decision.ask("GWG092", "This checkout can overwrite local changes or a branch. " + stop)
        elif pos and not git.ref_exists(pos[0]) and not any(x in args for x in ("-b", "--orphan")) \
                and (Path(repo) / pos[0]).exists():
            decision.ask("GWG092", f"`git checkout {pos[0]}` restores the file and discards its changes. " + stop)
    elif sub == "restore" and not ({"--staged", "-S"} & flags and not ({"--worktree", "-W"} & flags)):
        decision.ask("GWG093", "`git restore` discards changes in the working tree. " + stop)
    elif sub == "switch" and ({"--discard-changes", "-f", "--force", "-C", "--force-create"} & flags):
        decision.ask("GWG092", "This switch can discard local changes or reset an existing branch. " + stop)
    elif sub == "stash" and (not args or args[0] not in ("list", "show")):
        decision.ask("GWG094", "Stash operations hide or drop work; the guardian never runs them on its own. "
                     "Prefer committing on a work branch.")
    elif sub == "branch":
        pos = _positional(args)
        if {"-d", "-D", "--delete"} & flags:
            for name in pos or ["?"]:
                if name in protected:
                    decision.deny("GWG095", f"Deleting protected branch '{name}' is never allowed.")
                else:
                    decision.ask("GWG095", f"Deletes local branch '{name}'.")
        elif {"-m", "-M", "--move"} & flags:
            old = pos[0] if len(pos) == 2 else branch
            if old in protected:
                decision.deny("GWG096", f"Renaming protected branch '{old}' is never allowed here.")
            elif old and is_published(git, old, remote):
                decision.ask("GWG096", f"'{old}' is published on {remote}: a local rename does not rename "
                             f"the remote branch nor the open PR. Plan the switch before renaming.")
            elif "-M" in flags:
                decision.ask("GWG096", "`git branch -M` overwrites an existing branch with the same name.")
        elif {"-f", "--force"} & flags:
            decision.ask("GWG095", "`git branch -f` moves an existing branch.")
    elif sub == "rebase":
        if args[:1] and args[0] in ("--continue", "--abort", "--skip", "--quit", "--edit-todo", "--show-current-patch"):
            return
        if branch in protected:
            decision.deny("GWG097", f"Rebasing protected branch '{branch}' rewrites shared history.")
        elif branch and is_published(git, branch, remote):
            decision.ask("GWG097", f"'{branch}' is published: rebasing it rewrites history others may "
                         f"have fetched and requires a force push. Merging the base is the safe default.")
    elif sub == "merge":
        if args[:1] and args[0] in ("--continue", "--abort", "--quit"):
            return
        if branch == production:
            decision.deny("GWG098", f"Merging into '{production}' happens only through an approved PR, "
                          f"by the project lead.")
        elif branch in protected:
            protected_change("GWG098", "`git merge`")
    elif sub == "tag" and not ({"-l", "--list", "-v", "--verify"} & flags):
        if {"-d", "--delete"} & flags:
            decision.ask("GWG088", "Deletes a tag; release tags are protected on GitHub.")
        elif any(re.match(r"^v\d", a) for a in _positional(args, with_value=("-m", "-F", "-u"))):
            decision.ask("GWG088", "Creating a release tag is the project lead's decision.")
    elif sub in ("filter-branch", "filter-repo") or (sub == "reflog" and args[:1] == ["expire"]) or \
            (sub == "gc" and any(a.startswith("--prune") for a in args)) or \
            (sub == "update-ref" and "-d" in flags):
        decision.ask("GWG099", f"`git {sub}` rewrites or destroys history and recovery points. " + stop)


def hook_gh(decision, policy, cwd, args):
    if not args:
        return
    group, action = args[0], (args[1] if len(args) > 1 else "")
    rest = args[2:]
    production = policy["branches"]["production"]
    if group == "pr" and action == "merge":
        decision.deny("GWG100", "Merging pull requests is the project lead's role (AGENTS.md).")
    elif group == "pr" and action == "create":
        def opt(*names):
            for i, a in enumerate(rest):
                for n in names:
                    if a == n and i + 1 < len(rest):
                        return rest[i + 1]
                    if a.startswith(n + "="):
                        return a.split("=", 1)[1]
            return None
        repo = find_repo(cwd)
        if repo is None:
            return
        base = opt("--base", "-B") or policy["branches"]["integration"]
        head = opt("--head", "-H") or current_branch(Git(repo)) or ""
        title = opt("--title", "-t")
        body = opt("--body", "-b")
        for f in check_pr(repo, policy, base, head, title=title, body=body):
            if f.level == BLOCKING:
                decision.deny(f.code, f.message + " " + f.fix)
            elif f.level == WARNING:
                decision.warn(f.code, f.message + (" " + f.fix if f.fix else ""))
    elif group == "workflow" and action == "run":
        text = " ".join(rest)
        if "prod" in text or f"--ref {production}" in text or f"--ref={production}" in text:
            decision.deny("GWG101", "Production deployments are never started by an assistant: they go "
                          "through the approved release path and the 'prod' environment approval.")
        else:
            decision.ask("GWG101", "Starts a workflow (possibly a deployment).")
    elif group == "release" and action in ("create", "delete", "edit"):
        decision.ask("GWG102", "Publishing or changing a release is the project lead's decision.")
    elif group == "repo" and action in ("delete", "archive", "rename"):
        decision.deny("GWG103", f"`gh repo {action}` is never run by an assistant.")
    elif group == "api" and any(a in ("PUT", "PATCH", "DELETE") for a in args) and \
            re.search(r"protection|rulesets|branches|environments|git/refs", " ".join(args)):
        decision.ask("GWG103", "Changes repository settings (branches, protections or refs) through the API.")


def _shell_script(words):
    """The script of `bash -c '…'`, `sh -ec '…'` and the like, or None."""
    for i, w in enumerate(words[1:], start=1):
        if not w.startswith("-") or w.startswith("--"):
            return None
        if "c" in w[1:] and i + 1 < len(words):
            return words[i + 1]
    return None


def analyse(decision, policy, command, cwd, depth=0):
    """Walk a command line in order, tracking `cd`, and check every git and gh call."""
    if depth > 3:
        return
    text, live_bodies = strip_heredocs(command)
    for inner in substitutions(text) + [s for body in live_bodies for s in substitutions(body)]:
        analyse(decision, policy, inner, cwd, depth + 1)
    complete = []
    for words in split_commands(text, complete):
        words, run_cwd = strip_wrappers(words, cwd)
        if not words:
            continue
        prog = os.path.basename(words[0])
        if prog in ("cd", "pushd") and len(words) > 1 and words[1] != "-":
            target = os.path.expanduser(words[-1])
            if "$" not in target:
                cwd = os.path.normpath(os.path.join(cwd, target))
            continue
        script = _shell_script(words) if prog in SHELLS else None
        if script is not None:
            analyse(decision, policy, script, run_cwd, depth + 1)
        elif prog == "eval" and len(words) > 1:
            analyse(decision, policy, " ".join(words[1:]), run_cwd, depth + 1)
        elif prog in ("git", "git.exe"):
            repo, sub, args = parse_git(words, run_cwd)
            if sub:
                hook_git(decision, policy, repo, sub, args)
        elif prog in ("gh", "gh.exe"):
            hook_gh(decision, policy, run_cwd, words[1:])
    if complete and QUICK_FILTER.search(text):
        decision.warn("GWG080", "This command line could not be fully parsed (unbalanced quotes?); "
                      "its git and gh calls were checked from a rough split only.")


def hook_main(policy, payload):
    if os.environ.get("GIT_GUARDIAN_DISABLE") == "1":
        return None
    if payload.get("tool_name") != "Bash":
        return None
    command = (payload.get("tool_input") or {}).get("command") or ""
    if not QUICK_FILTER.search(command):
        return None
    cwd = payload.get("cwd") or os.getcwd()
    decision = Decision()
    analyse(decision, policy, command, cwd)
    decision.warnings = list(dict.fromkeys(decision.warnings))
    decision.reasons = list(dict.fromkeys(decision.reasons))
    header = f"git-workflow-guardian (policy: {policy['name']})"
    if decision.level:
        reason = header + "\n" + "\n".join(decision.reasons + decision.warnings)
        if decision.level == "deny":
            reason += ("\nNothing was run. Recovery: follow the suggestion above, or ask the developer; "
                       "see .claude/skills/git-workflow-guardian/README.md.")
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                       "permissionDecision": decision.level,
                                       "permissionDecisionReason": reason}}
    if decision.warnings:
        text = header + "\n" + "\n".join(decision.warnings)
        return {"systemMessage": text,
                "hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}}
    return None


def hook_failure(event, exc):
    """Fail open, but visibly: the developer must know the guard is not working."""
    text = (f"git-workflow-guardian is NOT checking this {('command' if event == 'PreToolUse' else 'session')}: "
            f"{exc}. The command is allowed. Fix the skill (python3 .claude/skills/git-workflow-guardian/"
            "scripts/guardian.py check) or set GIT_GUARDIAN_DISABLE=1 to silence this.")
    return {"systemMessage": text,
            "hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


# ── Output ───────────────────────────────────────────────────────────────────

def render_text(state, findings, title="Git workflow guardian"):
    lines = [f"{title} — policy: {state.get('policy')}"
             + ("" if state.get("policy_default", True) else " (override)")]
    if state.get("policy_description"):
        lines.append(f"  {state['policy_description']}")
    if "branch" in state:
        upstream = state.get("upstream")
        lines.append(f"Branch: {state.get('branch') or 'DETACHED at ' + str(state.get('detached_at'))}"
                     + (f" ({state.get('branch_kind')})" if state.get("branch_kind") else "")
                     + (f", upstream {upstream}" if upstream else ", not published"))
    tree = state.get("working_tree")
    if tree:
        lines.append(f"Working tree: {tree['staged']} staged, {tree['modified']} modified, "
                     f"{tree['untracked']} untracked")
    anc = state.get("ancestry")
    if anc:
        if anc["status"] == "unknown":
            lines.append("Ancestry: unknown")
        else:
            lines.append(f"Ancestry: {anc['status']} — fork point {anc['fork_point']} with {anc['expected']}, "
                         f"{anc['ahead']} ahead, {anc['behind']} behind"
                         + (f" (likely base: {anc['likely_base']})" if anc.get("likely_base") else ""))
    lines.append("")
    for f in sorted(findings, key=lambda f: -LEVEL_RANK[f.level]):
        lines.append(f"[{f.level}] {f.code} {f.message}")
        if f.rule:
            lines.append(f"    Rule: {f.rule}")
        if f.fix:
            lines.append(f"    Fix:  {f.fix}")
        if f.command:
            lines.append(f"    Suggested (not run): {f.command}")
    counts = {lvl: sum(1 for f in findings if f.level == lvl) for lvl in (BLOCKING, WARNING, INFO)}
    lines.append(f"Result: {counts[BLOCKING]} blocking, {counts[WARNING]} warning(s), {counts[INFO]} info. "
                 "Read-only check: nothing was changed.")
    return "\n".join(lines)


def emit(args, state, findings):
    if args.json:
        print(json.dumps({"state": state, "findings": [f.as_dict() for f in findings],
                          "exit_code": worst(findings)}, indent=2))
    else:
        print(render_text(state, findings))
    return worst(findings)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only Git workflow checks for IADAF.")
    parser.add_argument("--policy", choices=None, help="policy name (default: active_policy in policy.json)")
    parser.add_argument("--config", help="path to policy.json")
    parser.add_argument("--repo", default=".", help="repository path (default: current directory)")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("check")
    bn = sub.add_parser("branch-name")
    bn.add_argument("name")
    pr = sub.add_parser("pr")
    pr.add_argument("--base")
    pr.add_argument("--head")
    pr.add_argument("--title")
    pr.add_argument("--body")
    pr.add_argument("--github", metavar="NUMBER", help="also read PR NUMBER with `gh` (network)")
    sub.add_parser("migration")
    sub.add_parser("hook")
    sub.add_parser("session-start")
    args = parser.parse_args(argv)
    cmd = args.cmd or "check"

    if cmd == "hook":  # never exits non-zero: an error is reported, the command allowed
        try:
            payload = json.loads(sys.stdin.read() or "{}")
            command = str((payload.get("tool_input") or {}).get("command") or "")
            if os.environ.get("GIT_GUARDIAN_DISABLE") == "1" or not QUICK_FILTER.search(command):
                return 0  # fast path: nothing that can run git or gh, policy not even read
            result = hook_main(load_policy(args.config, args.policy), payload)
        except Exception as exc:  # noqa: BLE001 - fail open, visibly
            result = hook_failure("PreToolUse", exc)
        if result:
            print(json.dumps(result))
        return 0
    if cmd == "session-start":
        try:
            policy = load_policy(args.config, args.policy)
            repo = find_repo(args.repo)
            if repo is None:
                return 0
            state, findings = run_check(repo, policy)
        except Exception as exc:  # noqa: BLE001
            print(json.dumps(hook_failure("SessionStart", exc)))
            return 0
        serious = [f for f in findings if f.level != INFO]
        if serious:
            text = ("git-workflow-guardian: " + "; ".join(f"[{f.level}] {f.message}" for f in serious)
                    + " Run `/git-workflow-guardian` for details.")
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                     "additionalContext": text}}))
        return 0
    try:
        policy = load_policy(args.config, args.policy)
        repo = find_repo(args.repo)
        if cmd == "branch-name":
            state = {"policy": policy["name"], "policy_description": policy["description"]}
            findings = validate_branch_name(args.name, policy)
            if not findings:
                findings = [Finding(INFO, "GWG031", f"'{args.name}' is a valid {classify_branch(args.name, policy)} "
                                    f"branch name.")]
            return emit(args, state, findings)
        if repo is None:
            print("git-workflow-guardian: not inside a Git repository", file=sys.stderr)
            return 3
        if cmd == "check":
            state, findings = run_check(repo, policy)
            state["policy_default"] = policy["is_default"]
            return emit(args, state, findings)
        if cmd == "pr":
            gh_data = fetch_github_pr(repo, args.github) if args.github else None
            head = args.head or (gh_data or {}).get("headRefName") or current_branch(Git(repo))
            base = args.base or (gh_data or {}).get("baseRefName")
            if not base or not head:
                parser.error("pr needs --base (and --head when HEAD is detached), or --github NUMBER")
            title = args.title if args.title is not None else (gh_data or {}).get("title")
            body = args.body if args.body is not None else (gh_data or {}).get("body")
            findings = check_pr(repo, policy, base, head, title=title, body=body, github=gh_data)
            state = {"policy": policy["name"], "policy_description": policy["description"],
                     "pr": f"{head} -> {base}"}
            return emit(args, state, findings)
        if cmd == "migration":
            data = load_policy(args.config, "current"), load_policy(args.config, "target")
            report = migration_report(Git(repo), *data)
            findings = migration_findings(Git(repo), data[1])
            if args.json:
                print(json.dumps({"report": report, "findings": [f.as_dict() for f in findings]}, indent=2))
            else:
                print("Branch convention migration (read-only report; nothing is changed)")
                for b, row in report["branches"].items():
                    print(f"  {b:10} {row['ref'] or 'absent':25} {row['commit'] or ''}")
                for d in report["divergence"]:
                    keys = [k for k in d if k.startswith("only_in_")]
                    print(f"  {d['from']} vs {d['to']}: " + ", ".join(
                        f"{d[k]} commit(s) only in {k[len('only_in_'):]}" for k in keys))
                print("  Target 'dev' branch present: " + ("yes" if report["target_ready"] else "no"))
                for f in findings:
                    print(f"[{f.level}] {f.code} {f.message}")
                print("Next steps: MIGRATION.md (requires the team's explicit approval).")
            return 0
    except ConfigError as exc:
        print(f"git-workflow-guardian: {exc}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
