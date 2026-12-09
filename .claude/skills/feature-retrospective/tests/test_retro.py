"""Tests for retro.py. Temporary repositories and sample metadata only: no network,
no GitHub, and the real repository is never touched.

Run: python3 -m unittest discover -s .claude/skills/feature-retrospective/tests -v
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import retro  # noqa: E402

HEADER = "# Retrospective backlog\n\nIntro.\n"


def add(text, entry_id, title=None, date=None, **fields):
    pairs = [(k.replace("_", "-"), v) for k, v in fields.items()]
    return retro.upsert(text, entry_id, title, date, fields=pairs)


class Backlog(unittest.TestCase):
    def test_entry_creation(self):
        text, action = add(HEADER, "ISM-12", "Login page", "2026-11-03", Type="Feature", PR="#40")
        self.assertEqual(action, "created")
        self.assertIn("<!-- retro-id: ISM-12 -->\n### 2026-11-03 — ISM-12 Login page", text)
        self.assertIn("## November 2026", text)
        self.assertEqual(retro.lint(text), [])

    def test_entry_update_keeps_one_entry_and_the_date(self):
        text, _ = add(HEADER, "ISM-12", "Login page", "2026-11-03", Type="Feature", Goal="Sign in")
        text, action = add(text, "ISM-12", date="2026-12-01", Verification="Tested: CI result verified")
        self.assertEqual(action, "updated")
        self.assertEqual(text.count("retro-id: ISM-12"), 1)
        self.assertIn("2026-11-03", text)          # a recorded date is not moved
        self.assertNotIn("2026-12-01", text)
        self.assertIn("- Goal: Sign in", text)     # other fields kept
        text, _ = retro.upsert(text, "ISM-12", date="2026-12-01", set_date=True)
        self.assertIn("### 2026-12-01", text)

    def test_deduplication_by_canonical_id(self):
        text, _ = add(HEADER, "GH-7", "Fix upload", "2026-10-01", Type="Fix")
        again, action = add(text, "GH-7", "Fix upload", "2026-10-01", Type="Fix")
        self.assertEqual(action, "unchanged")
        self.assertEqual(again, text)
        dup = text + "\n<!-- retro-id: GH-7 -->\n### 2026-10-02 — #7 Fix upload\n\n- Type: Fix\n"
        self.assertTrue(any("duplicate" in p for p in retro.lint(dup)))
        with self.assertRaises(retro.RetroError):
            add(dup, "GH-7", Goal="x")

    def test_multiple_prs_enrich_one_entry(self):
        text, _ = add(HEADER, "ISM-5", "Reminders", "2026-11-01", Type="Feature", PR="#10")
        text, _ = retro.upsert(text, "ISM-5", adds=[("PR", "#12, #10")])
        text, _ = retro.upsert(text, "ISM-5", adds=[("PR", "#12")])
        self.assertIn("- PR: #10, #12", text)
        self.assertEqual(text.count("retro-id: ISM-5"), 1)

    def test_work_without_ticket_uses_fallback_id(self):
        text, _ = add(HEADER, "MAINT-20261209-docker-cleanup", "Docker cleanup", "2026-12-09",
                      Type="Maintenance")
        self.assertIn("### 2026-12-09 — Docker cleanup", text)
        with self.assertRaises(retro.RetroError):
            add(HEADER, "docker cleanup", "Docker cleanup", "2026-12-09", Type="Maintenance")

    def test_unknown_date_goes_last(self):
        text, _ = add(HEADER, "GH-3", "Old work", "unknown", Type="Fix")
        text, _ = add(text, "GH-4", "Dated work", "2025-12-17", Type="Fix")
        self.assertLess(text.index("## December 2025"), text.index("## Undated"))
        self.assertIn("### Date unknown — #3 Old work", text)
        self.assertEqual(retro.lint(text), [])

    def test_historical_ordering(self):
        text = HEADER
        for i, day in (("GH-3", "2026-11-05"), ("GH-1", "2025-12-17"), ("GH-2", "2026-01-15")):
            text, _ = add(text, i, "Work " + i, day, Type="Feature")
        order = [text.index(f"retro-id: GH-{n}") for n in (1, 2, 3)]
        self.assertEqual(order, sorted(order))
        swapped = text.replace("2025-12-17", "2027-01-01")
        self.assertTrue(any("chronological" in p for p in retro.lint(swapped)))

    def test_maximum_entry_length(self):
        fields = {name: "x" for name in retro.FIELDS if name not in ("Type", "Status")}
        text, _ = add(HEADER, "GH-9", "Long", "2026-01-01", Type="Fix", **{k.replace("-", "_"): v for k, v in fields.items()})
        self.assertLessEqual(retro.entry_lines(retro.parse_backlog(text)[1][0]), retro.MAX_LINES)
        extra = "".join(f"- Decisions: d{i}\n" for i in range(8))
        long_entry = text.rstrip() + "\n" + extra
        problems = retro.lint(long_entry)
        self.assertTrue(any("maximum" in p or "outside" in p for p in problems), problems)

    def test_type_is_checked(self):
        with self.assertRaises(retro.RetroError):
            add(HEADER, "GH-1", "Thing", "2026-01-01", Type="Stuff")


def pr(number, head, state="MERGED", base="main", merged="2026-01-10T10:00:00Z", files=3,
       title="Work", closes=(), **extra):
    return dict(number=number, head=head, base=base, state=state, title=title,
                merged_at=merged if state == "MERGED" else None, created_at="2026-01-01T00:00:00Z",
                changed_files=files, merge_commit=f"sha{number}" if state == "MERGED" else None,
                closes=list(closes), **extra)


def issue(number, state="closed", reason="completed", title="An issue"):
    return dict(number=number, title=title, state=state, state_reason=reason if state == "closed" else None,
                url=f"https://example.invalid/issues/{number}", closed_at=None)


ALL_REACHABLE = staticmethod(lambda sha: True)


class Classify(unittest.TestCase):
    def run_classify(self, issues, prs, reachable=lambda sha: True, subject=lambda sha: ""):
        return retro.classify(issues, prs, reachable, subject)

    def item(self, result, number):
        return next(i for i in result["items"] if number in i["prs"])

    def test_multiple_prs_for_one_issue_make_one_item(self):
        r = self.run_classify([issue(1)], [pr(2, "feat/ism-4-x", title="feat: a (ISM-4)", closes=[1]),
                                          pr(3, "feat/ism-4-x", base="code", merged="2026-01-12T00:00:00Z")])
        self.assertEqual(len(r["items"]), 1)
        self.assertEqual(self.item(r, 2)["prs"], [2, 3])
        self.assertEqual(self.item(r, 2)["id"], "ISM-4")
        self.assertEqual(self.item(r, 2)["date"], "2026-01-10")   # earliest delivery

    def test_linear_id_is_not_the_issue_number(self):
        r = self.run_classify([issue(154, "open")], [pr(5, "docs/ism-154-x", state="OPEN")])
        self.assertEqual(self.item(r, 5)["id"], "ISM-154")
        self.assertEqual(r["issues"][0]["prs"], [])               # not linked to #154

    def test_squash_subject_and_body_give_the_ticket(self):
        r = self.run_classify([], [pr(6, "fix/53-x", title="fix(db): x"),
                                   pr(7, "fix/42-y", title="fix(db): y", body_tickets=["ISM-13"])],
                              subject=lambda sha: "fix(db): x (ISM-23) (#6)" if sha == "sha6" else "")
        self.assertEqual(self.item(r, 6)["id"], "ISM-23")
        self.assertEqual(self.item(r, 7)["id"], "ISM-13")

    def test_open_issue_without_delivery(self):
        r = self.run_classify([issue(8, "open")], [])
        self.assertEqual(r["issues"][0]["status"], "open")

    def test_closed_issue_without_implementation(self):
        r = self.run_classify([issue(9, reason="not_planned"), issue(10, reason="duplicate"),
                               issue(11, reason="completed")], [])
        status = {i["number"]: i["status"] for i in r["issues"]}
        self.assertEqual(status, {9: "closed-without-delivery", 10: "closed-without-delivery",
                                  11: "uncertain"})            # closed is not delivered

    def test_closed_issue_whose_pr_is_not_in_dev_v1(self):
        r = self.run_classify([issue(12)], [pr(13, "docs/ism-2-x", base="docs/ism-1-parent", closes=[12])],
                              reachable=lambda sha: None)
        self.assertEqual(self.item(r, 13)["status"], "open")
        self.assertEqual(r["issues"][0]["status"], "open")

    def test_missing_github_metadata(self):
        r = self.run_classify([], [pr(14, "feat/x", files=None), dict(number=15, state="MERGED")],
                              reachable=lambda sha: None)
        self.assertEqual(self.item(r, 14)["status"], "uncertain")
        self.assertEqual(self.item(r, 15)["status"], "uncertain")
        self.assertIsNone(self.item(r, 15)["date"])

    def test_empty_merge_and_sync_prs_are_not_deliveries(self):
        r = self.run_classify([], [pr(16, "copilot/wip", files=0), pr(17, "code"), pr(18, "dev_v1")])
        self.assertEqual(self.item(r, 16)["status"], "closed-without-delivery")
        self.assertEqual(r["sync_prs"], [17, 18])

    def test_work_without_ticket_gets_stable_fallback(self):
        prs = [pr(19, "copilot/implement-api-gateway", title="Implement gateway",
                  merged="2025-12-17T10:00:00Z")]
        first = self.run_classify([], prs)["items"][0]["id"]
        self.assertEqual(first, "FEAT-20251217-implement-api-gateway")
        self.assertEqual(self.run_classify([], prs)["items"][0]["id"], first)

    def test_repeated_bootstrap_is_identical(self):
        issues = [issue(1), issue(2, "open")]
        prs = [pr(3, "feat/ism-1-a", title="feat: a (ISM-1)", closes=[1]), pr(4, "fix/b", state="OPEN", closes=[2])]
        a = retro.render_inventory(self.run_classify(issues, prs), "o/r", "2026-12-09")
        b = retro.render_inventory(self.run_classify(issues, prs), "o/r", "2026-12-09")
        self.assertEqual(a, b)
        self.assertIn("| #2 |", a)
        self.assertNotIn("| #1 |", a)                           # delivered: not in the inventory
        text = HEADER
        for _ in range(2):
            text, _ = add(text, "ISM-1", "A", "2026-01-10", Type="Feature", PR="#3")
        self.assertEqual(text.count("retro-id: ISM-1"), 1)


class Repo:
    """A throwaway repository with an isolated Git configuration."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = self.tmp.name
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.path.join(self.path, ".gitconfig-test"),
                        GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "dev@example.invalid")
        self.git("config", "user.name", "Dev")
        self.write("README.md", "hello\n")
        self.write(".gitignore", ".gitconfig-test\n")
        self.git("add", "README.md", ".gitignore")
        self.git("commit", "-q", "-m", "init")

    def git(self, *args, env=None):
        return subprocess.run(["git", "-C", self.path, *args], check=True, capture_output=True,
                              text=True, env=env or self.env).stdout

    def write(self, rel, text):
        full = os.path.join(self.path, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(text)


class Hooks(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.tmp.cleanup)
        self.old_env = {k: os.environ.get(k) for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM",
                                                         retro.DISABLE_ENV)}
        os.environ.update(GIT_CONFIG_GLOBAL=self.repo.env["GIT_CONFIG_GLOBAL"], GIT_CONFIG_NOSYSTEM="1")
        os.environ.pop(retro.DISABLE_ENV, None)
        self.addCleanup(self.restore_env)
        retro.hook_session_start(self.repo.path, {"session_id": "s1", "source": "startup"})

    def restore_env(self):
        for k, v in self.old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def stop(self, **payload):
        return retro.hook_stop(self.repo.path, dict(session_id="s1", **payload))

    def feature(self):
        self.repo.write("src/feature.py", "def feature():\n    return 1\n\n\nprint(feature())\n")

    def test_read_only_session_is_skipped(self):
        self.assertIsNone(self.stop())

    def test_substantive_change_reminds_once(self):
        self.feature()
        out = self.stop()
        self.assertEqual(out["decision"], "block")
        self.assertIn("src/feature.py", out["reason"])
        self.assertIsNone(self.stop())                          # same changes: no loop
        self.repo.write("src/other.py", "x = 1\ny = 2\nz = 3\n")
        self.assertEqual(self.stop()["decision"], "block")      # new work: one new reminder

    def test_stop_hook_active_never_blocks(self):
        self.feature()
        self.assertIsNone(self.stop(stop_hook_active=True))

    def test_retrospective_only_change_is_not_recursive(self):
        self.repo.write(retro.BACKLOG, HEADER)
        self.repo.write("docs/retrospective/BOOTSTRAP_REPORT.md", "# Report\n\nlots\nof\nlines\n")
        self.assertIsNone(self.stop())

    def test_updated_retrospective_satisfies_the_reminder(self):
        self.feature()
        self.repo.write(retro.BACKLOG, HEADER)
        self.assertIsNone(self.stop())

    def test_trivial_typo_is_skipped(self):
        self.repo.write("README.md", "helo\n")
        self.assertIsNone(self.stop())

    def test_committed_work_in_the_session_counts(self):
        self.feature()
        self.repo.git("add", "src/feature.py")
        self.repo.git("commit", "-q", "-m", "feat: feature")
        self.assertEqual(self.stop()["decision"], "block")

    def test_git_only_pull_of_others_work_is_skipped(self):
        other = dict(self.repo.env, GIT_AUTHOR_EMAIL="other@example.invalid",
                     GIT_COMMITTER_EMAIL="other@example.invalid")
        self.repo.write("src/theirs.py", "a = 1\nb = 2\nc = 3\n")
        self.repo.git("add", "src/theirs.py")
        self.repo.git("commit", "-q", "-m", "their work", env=other)
        self.repo.git("merge", "-q", "--no-ff", "-m", "merge", "HEAD~1", env=self.repo.env)
        self.assertIsNone(self.stop())

    def test_disable_variable(self):
        self.feature()
        os.environ[retro.DISABLE_ENV] = "1"
        self.assertIsNone(self.stop())

    def test_hook_cli_fails_open(self):
        script = os.path.join(os.path.dirname(__file__), "..", "scripts", "retro.py")
        r = subprocess.run([sys.executable, "-B", script, "--repo", "/nonexistent", "stop-hook"],
                           input="not json", capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("feature-retrospective stop-hook failed", json.loads(r.stdout)["systemMessage"])

    def test_state_lives_outside_the_working_tree(self):
        self.feature()
        self.stop()
        status = self.repo.git("status", "--porcelain")
        self.assertNotIn("sessions.json", status)


if __name__ == "__main__":
    unittest.main()
